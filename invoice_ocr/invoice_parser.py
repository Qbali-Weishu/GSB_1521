import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass
class InvoiceInfo:
    invoice_code: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    buyer_name: Optional[str] = None
    buyer_tax_id: Optional[str] = None
    amount_total: Optional[float] = None
    tax_total: Optional[float] = None
    file_name: Optional[str] = None
    validation_errors: List[str] = None
    confidence: float = 0.0

    def __post_init__(self):
        if self.validation_errors is None:
            self.validation_errors = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            '发票代码': self.invoice_code or '',
            '发票号码': self.invoice_number or '',
            '开票日期': self.invoice_date or '',
            '购买方名称': self.buyer_name or '',
            '购买方税号': self.buyer_tax_id or '',
            '金额合计': self.amount_total if self.amount_total is not None else '',
            '税额合计': self.tax_total if self.tax_total is not None else '',
            '文件名': self.file_name or '',
            '校验错误': '; '.join(self.validation_errors) if self.validation_errors else '',
            '置信度': f"{self.confidence:.2f}"
        }


class FuzzyMatcher:
    @staticmethod
    def similarity(s1: str, s2: str) -> float:
        s1_clean = re.sub(r'[\s:：]+', '', s1).lower()
        s2_clean = re.sub(r'[\s:：]+', '', s2).lower()
        return SequenceMatcher(None, s1_clean, s2_clean).ratio()
    
    @staticmethod
    def contains_keyword(text: str, keywords: List[str], threshold: float = 0.4) -> Optional[Tuple[str, float]]:
        text_clean = re.sub(r'[\s:：]+', '', text).lower()
        
        for keyword in keywords:
            keyword_clean = re.sub(r'[\s:：]+', '', keyword).lower()
            
            if keyword_clean in text_clean:
                return (keyword, 1.0)
            
            score = FuzzyMatcher.similarity(text_clean, keyword_clean)
            if score >= threshold:
                return (keyword, score)
            
            min_len = min(len(text_clean), len(keyword_clean))
            for i in range(len(text_clean) - min_len + 1):
                substr = text_clean[i:i + min_len]
                if SequenceMatcher(None, substr, keyword_clean).ratio() >= threshold:
                    return (keyword, SequenceMatcher(None, substr, keyword_clean).ratio())
        
        return None
    
    @staticmethod
    def fuzzy_contains(text: str, keywords: List[str], threshold: float = 0.3) -> bool:
        return FuzzyMatcher.contains_keyword(text, keywords, threshold) is not None


class SmartInvoiceParser:
    def __init__(self):
        self.invoice = InvoiceInfo()
        self.all_text_blocks: List[Dict] = []
        
        self.all_12_digit_codes: List[Dict] = []
        self.all_8_digit_numbers: List[Dict] = []
        self.all_valid_dates: List[Dict] = []
        self.all_tax_ids: List[Dict] = []
        self.all_amount_values: List[Dict] = []
        self.all_company_names: List[Dict] = []
        
        self.buyer_section_y: Optional[float] = None
    
    def parse_from_ocr_results(self, ocr_results: List[Dict[str, Any]], 
                                 file_name: Optional[str] = None) -> InvoiceInfo:
        self.invoice = InvoiceInfo(file_name=file_name)
        
        if not ocr_results:
            return self.invoice
        
        self.all_text_blocks = ocr_results
        
        self._collect_all_candidates()
        self._find_buyer_section()
        self._extract_code_and_number()
        self._extract_date()
        self._extract_buyer_info()
        self._extract_amounts()
        
        self.invoice.confidence = self._calculate_confidence()
        
        return self.invoice

    def parse_from_plain_text(self, text: str, file_name: Optional[str] = None) -> InvoiceInfo:
        lines = text.split('\n')
        
        ocr_results = []
        y_pos = 0
        for line in lines:
            line = line.strip()
            if line:
                ocr_results.append({
                    'text': line,
                    'x': 0,
                    'y': y_pos,
                    'width': len(line) * 10,
                    'height': 20
                })
                y_pos += 30
        
        return self.parse_from_ocr_results(ocr_results, file_name)

    def _is_valid_year(self, year: int) -> bool:
        return 2015 <= year <= 2030
    
    def _is_valid_month(self, month: int) -> bool:
        return 1 <= month <= 12
    
    def _is_valid_day(self, day: int) -> bool:
        return 1 <= day <= 31
    
    def _is_likely_bank_card(self, value: str) -> bool:
        if not value:
            return False
        
        if len(value) < 15 or len(value) > 20:
            return False
        
        bank_card_prefixes = [
            '62', '60', '61', '66', '69',
            '88', '81', '82', '83', '84', '86', '87', '89',
            '94', '95', '96', '97', '98', '99',
            '40', '41', '42', '43', '44', '45', '46', '47', '48', '49',
            '50', '51', '52', '53', '54', '55', '56', '57', '58', '59',
            '30', '31', '32', '33', '34', '35', '36', '37', '38', '39'
        ]
        
        tax_id_prefixes = ['91', '92', '93']
        
        if len(value) >= 2:
            prefix = value[:2]
            if prefix in tax_id_prefixes:
                return False
            if prefix in bank_card_prefixes:
                return True
        
        if len(value) >= 4:
            prefix4 = value[:4]
            if prefix4 in ['6222', '6217', '6216', '6227', '6228', '6214', '6212', '6205']:
                return True
        
        return False
    
    def _find_buyer_section(self):
        buyer_keywords = ['购买方', '购买方信息', '买方信息', '付款方']
        
        for block in self.all_text_blocks:
            text = block.get('text', '')
            y = block.get('y', 0)
            
            if FuzzyMatcher.contains_keyword(text, buyer_keywords, 0.4):
                self.buyer_section_y = y
                return
    
    def _collect_all_candidates(self):
        self.all_12_digit_codes = []
        self.all_8_digit_numbers = []
        self.all_valid_dates = []
        self.all_tax_ids = []
        self.all_amount_values = []
        self.all_company_names = []
        self.all_possible_numbers = []
        
        for block in self.all_text_blocks:
            text = block.get('text', '')
            y = block.get('y', 0)
            x = block.get('x', 0)
            
            digit_matches = re.findall(r'\d+', text)
            for digits in digit_matches:
                if len(digits) == 12:
                    self.all_12_digit_codes.append({
                        'value': digits, 'y': y, 'x': x, 'text': text
                    })
                elif len(digits) == 8:
                    if not (text.startswith('20') and self._is_valid_year(int(digits[:4]))):
                        self.all_8_digit_numbers.append({
                            'value': digits, 'y': y, 'x': x, 'text': text
                        })
                
                if 7 <= len(digits) <= 14:
                    self.all_possible_numbers.append({
                        'value': digits, 'y': y, 'x': x, 'text': text, 'length': len(digits)
                    })
            
            date_patterns = [
                r'(\d{4})年(\d{1,2})月(\d{1,2})日',
                r'(\d{4})-(\d{1,2})-(\d{1,2})',
                r'(\d{4})/(\d{1,2})/(\d{1,2})',
                r'(\d{4})\.(\d{1,2})\.(\d{1,2})',
            ]
            
            for pattern in date_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    try:
                        year = int(match[0])
                        month = int(match[1])
                        day = int(match[2])
                        if self._is_valid_year(year) and self._is_valid_month(month) and self._is_valid_day(day):
                            date_str = f"{year}年{month:02d}月{day:02d}日"
                            self.all_valid_dates.append({
                                'value': date_str, 'y': y, 'x': x, 'text': text,
                                'year': year, 'month': month, 'day': day
                            })
                    except:
                        pass
            
            tax_pattern_strict = r'[9][123][0-9A-Za-z]{16}'
            tax_matches_strict = re.findall(tax_pattern_strict, text)
            for tm in tax_matches_strict:
                tm_upper = tm.upper()
                if len(tm_upper) == 18 and tm_upper[:2] in ['91', '92', '93']:
                    if not self._is_likely_bank_card(tm_upper):
                        already_exists = False
                        for existing in self.all_tax_ids:
                            if existing['value'] == tm_upper:
                                already_exists = True
                                break
                        if not already_exists:
                            self.all_tax_ids.append({
                                'value': tm_upper, 'y': y, 'x': x, 'text': text, 'confidence': 1.0
                            })
            
            tax_pattern_loose = r'[A-Za-z0-9]{15,20}'
            tax_matches_loose = re.findall(tax_pattern_loose, text)
            for tm in tax_matches_loose:
                tm_upper = tm.upper()
                if 15 <= len(tm_upper) <= 20:
                    if self._is_likely_bank_card(tm_upper):
                        continue
                    
                    if tm_upper[:2] in ['91', '92', '93']:
                        confidence = 0.9
                    elif re.match(r'^[A-Z]{2}', tm_upper):
                        confidence = 0.6
                    else:
                        confidence = 0.3
                    
                    already_exists = False
                    for existing in self.all_tax_ids:
                        if existing['value'][:15] == tm_upper[:15]:
                            already_exists = True
                            break
                    if not already_exists:
                        self.all_tax_ids.append({
                            'value': tm_upper, 'y': y, 'x': x, 'text': text, 'confidence': confidence
                        })
            
            amount_patterns = [
                r'[￥¥¥#]?\s*([\d,]+\.\d{1,2})',
                r'[:：]\s*[#￥¥¥]?\s*([\d,]+\.\d{1,2})',
            ]
            
            for pattern in amount_patterns:
                amt_matches = re.findall(pattern, text)
                for amt_str in amt_matches:
                    try:
                        amt = float(re.sub(r'[,，]', '', amt_str))
                        if amt > 0:
                            has_exclude_keyword_exact = '价税' in text or '大写' in text
                            has_exclude_kw = has_exclude_keyword_exact or FuzzyMatcher.fuzzy_contains(text, ['价税', '大写'], 0.8)
                            
                            has_amount_kw = False
                            has_tax_kw = False
                            
                            has_total_keyword_exact = '价税合计' in text or '合计' in text or '总计' in text or '大写' in text
                            has_total_kw = has_total_keyword_exact or FuzzyMatcher.fuzzy_contains(text, ['价税合计', '合计', '总计', '大写'], 0.7)
                            
                            if not has_exclude_kw:
                                text_clean = re.sub(r'[\s:：￥¥¥#]+', '', text)
                                
                                has_amount_in_text = '金额' in text_clean or '金额合计' in text_clean or '合计金额' in text_clean
                                has_tax_in_text = '税额' in text_clean or '税额合计' in text_clean or '合计税额' in text_clean
                                
                                if has_amount_in_text and not has_tax_in_text:
                                    has_amount_kw = True
                                elif has_tax_in_text and not has_amount_in_text:
                                    has_tax_kw = True
                                elif has_amount_in_text and has_tax_in_text:
                                    amt_idx = text.find(amt_str)
                                    amount_keyword_idx = text.find('金额')
                                    tax_keyword_idx = text.find('税额')
                                    
                                    if amount_keyword_idx >= 0 and tax_keyword_idx >= 0:
                                        if amount_keyword_idx < tax_keyword_idx:
                                            if amt_idx < tax_keyword_idx:
                                                has_amount_kw = True
                                            else:
                                                has_tax_kw = True
                                        else:
                                            if amt_idx < amount_keyword_idx:
                                                has_tax_kw = True
                                            else:
                                                has_amount_kw = True
                            
                            already_exists = False
                            for existing in self.all_amount_values:
                                if abs(existing['value'] - amt) < 0.01:
                                    already_exists = True
                                    if has_amount_kw and not existing['has_amount_keyword']:
                                        existing['has_amount_keyword'] = True
                                    if has_tax_kw and not existing['has_tax_keyword']:
                                        existing['has_tax_keyword'] = True
                                    if has_total_kw and not existing['has_total_keyword']:
                                        existing['has_total_keyword'] = True
                                    break
                            
                            if not already_exists:
                                self.all_amount_values.append({
                                    'value': amt, 'y': y, 'x': x, 'text': text,
                                    'has_amount_keyword': has_amount_kw,
                                    'has_tax_keyword': has_tax_kw,
                                    'has_total_keyword': has_total_kw
                                })
                    except:
                        pass
            
            company_keywords = ['公司', '有限公司', '科技', '传媒', '贸易', '实业', '集团', '有限责任']
            for kw in company_keywords:
                if kw in text:
                    clean_name = self._extract_company_name(text)
                    if clean_name and len(clean_name) >= 4:
                        already_exists = False
                        for existing in self.all_company_names:
                            if existing['value'] == clean_name:
                                already_exists = True
                                break
                        if not already_exists:
                            self.all_company_names.append({
                                'value': clean_name, 'y': y, 'x': x, 'text': text
                            })
                    break

    def _extract_company_name(self, text: str) -> Optional[str]:
        text_clean = re.sub(r'^[名称：:\s]+', '', text).strip()
        text_clean = re.sub(r'^[：:]+', '', text_clean).strip()
        
        stop_keywords = ['纳税人识别号', '地址', '开户行', '电话', '税号', '纳税人', '地址、', '开户行及账号', '账号']
        
        for stop in stop_keywords:
            idx = text_clean.find(stop)
            if idx > 0:
                text_clean = text_clean[:idx].strip()
        
        if re.match(r'^[\d\s:：.]+$', text_clean):
            return None
        
        exclude_keywords = ['发票', '代码', '号码', '日期', '金额', '税额', '合计', '价税', '开户行', '地址', '电话', '纳税人', '识别号', '名称：']
        for kw in exclude_keywords:
            if kw in text_clean and len(text_clean) < len(kw) + 5:
                return None
        
        if len(text_clean) >= 4:
            return text_clean
        
        return None

    def _extract_code_and_number(self):
        code_keywords = ['发票代码', '代码', '发票代', '票代码']
        number_keywords = ['发票号码', '号码', '发票号', '票号码']
        
        code_keyword_blocks = []
        number_keyword_blocks = []
        
        for block in self.all_text_blocks:
            text = block.get('text', '')
            y = block.get('y', 0)
            
            if FuzzyMatcher.contains_keyword(text, code_keywords, 0.3):
                code_keyword_blocks.append({'block': block, 'y': y})
            
            if FuzzyMatcher.contains_keyword(text, number_keywords, 0.3):
                number_keyword_blocks.append({'block': block, 'y': y})
        
        if code_keyword_blocks:
            code_keyword_blocks.sort(key=lambda x: x['y'])
            best_code_block = code_keyword_blocks[0]['block']
            keyword_y = best_code_block.get('y', 0)
            
            digit_matches = re.findall(r'\d+', best_code_block.get('text', ''))
            for digits in digit_matches:
                if len(digits) == 12:
                    if self._is_valid_invoice_code(digits):
                        self.invoice.invoice_code = digits
                        break
            
            if self.invoice.invoice_code is None:
                for digits in digit_matches:
                    if len(digits) == 10:
                        if self._is_valid_invoice_code(digits):
                            self.invoice.invoice_code = digits
                            break
            
            if self.invoice.invoice_code is None:
                nearby_codes_12 = []
                for code in self.all_possible_numbers:
                    if code['length'] == 12:
                        if abs(code['y'] - keyword_y) < 1000:
                            if self._is_valid_invoice_code(code['value']):
                                nearby_codes_12.append(code)
                
                if nearby_codes_12:
                    nearby_codes_12.sort(key=lambda c: abs(c['y'] - keyword_y))
                    self.invoice.invoice_code = nearby_codes_12[0]['value']
            
            if self.invoice.invoice_code is None:
                nearby_codes = []
                for code in self.all_possible_numbers:
                    if 10 <= code['length'] <= 14:
                        if abs(code['y'] - keyword_y) < 1000:
                            if self._is_valid_invoice_code(code['value']):
                                nearby_codes.append(code)
                
                if nearby_codes:
                    nearby_codes.sort(key=lambda c: (abs(c['y'] - keyword_y), -c['length']))
                    self.invoice.invoice_code = nearby_codes[0]['value']
                    if len(self.invoice.invoice_code) != 12:
                        self.invoice.validation_errors.append(f"发票代码长度异常: {len(self.invoice.invoice_code)}位（标准应为12位）")
        
        if number_keyword_blocks:
            number_keyword_blocks.sort(key=lambda x: x['y'])
            best_number_block = number_keyword_blocks[0]['block']
            keyword_y = best_number_block.get('y', 0)
            
            digit_matches = re.findall(r'\d+', best_number_block.get('text', ''))
            for digits in digit_matches:
                if len(digits) == 8:
                    if digits != self.invoice.invoice_code:
                        if self._is_valid_invoice_number(digits):
                            self.invoice.invoice_number = digits
                            break
            
            if self.invoice.invoice_number is None:
                nearby_numbers_8 = []
                for num in self.all_possible_numbers:
                    if num['length'] == 8:
                        if abs(num['y'] - keyword_y) < 1000:
                            if num['value'] != self.invoice.invoice_code:
                                if self._is_valid_invoice_number(num['value']):
                                    nearby_numbers_8.append(num)
                
                if nearby_numbers_8:
                    nearby_numbers_8.sort(key=lambda n: abs(n['y'] - keyword_y))
                    self.invoice.invoice_number = nearby_numbers_8[0]['value']
            
            if self.invoice.invoice_number is None:
                nearby_numbers = []
                for num in self.all_possible_numbers:
                    if 7 <= num['length'] <= 10:
                        if abs(num['y'] - keyword_y) < 1000:
                            if num['value'] != self.invoice.invoice_code:
                                if self._is_valid_invoice_number(num['value']):
                                    nearby_numbers.append(num)
                
                if nearby_numbers:
                    nearby_numbers.sort(key=lambda n: (abs(n['y'] - keyword_y), -abs(n['length'] - 8)))
                    self.invoice.invoice_number = nearby_numbers[0]['value']
                    if len(self.invoice.invoice_number) != 8:
                        self.invoice.validation_errors.append(f"发票号码长度异常: {len(self.invoice.invoice_number)}位（标准应为8位）")
        
        if self.invoice.invoice_code is None:
            for code in self.all_possible_numbers:
                if code['length'] == 12 and self._is_valid_invoice_code(code['value']):
                    self.invoice.invoice_code = code['value']
                    break
            
            if self.invoice.invoice_code is None:
                for code in self.all_possible_numbers:
                    if 10 <= code['length'] <= 14 and self._is_valid_invoice_code(code['value']):
                        self.invoice.invoice_code = code['value']
                        if len(self.invoice.invoice_code) != 12:
                            self.invoice.validation_errors.append(f"发票代码长度异常: {len(self.invoice.invoice_code)}位（标准应为12位）")
                        break
        
        if self.invoice.invoice_number is None:
            for num in self.all_possible_numbers:
                if num['length'] == 8 and num['value'] != self.invoice.invoice_code:
                    if self._is_valid_invoice_number(num['value']):
                        self.invoice.invoice_number = num['value']
                        break
            
            if self.invoice.invoice_number is None:
                for num in self.all_possible_numbers:
                    if 7 <= num['length'] <= 10 and num['value'] != self.invoice.invoice_code:
                        if self._is_valid_invoice_number(num['value']):
                            self.invoice.invoice_number = num['value']
                            if len(self.invoice.invoice_number) != 8:
                                self.invoice.validation_errors.append(f"发票号码长度异常: {len(self.invoice.invoice_number)}位（标准应为8位）")
                            break
    
    def _is_valid_invoice_code(self, code: str) -> bool:
        if code is None:
            return False
        if not re.match(r'^\d+$', code):
            return False
        if 10 <= len(code) <= 14:
            return True
        return False
    
    def _is_valid_invoice_number(self, number: str) -> bool:
        if number is None:
            return False
        if not re.match(r'^\d+$', number):
            return False
        if 7 <= len(number) <= 10:
            return True
        return False

    def _extract_date(self):
        date_keywords = ['开票日期', '日期', '开票日', '票日期', '曰期']
        
        date_keyword_blocks = []
        
        for block in self.all_text_blocks:
            text = block.get('text', '')
            y = block.get('y', 0)
            
            if FuzzyMatcher.contains_keyword(text, date_keywords, 0.3):
                date_keyword_blocks.append({'block': block, 'y': y})
        
        if date_keyword_blocks and self.all_valid_dates:
            date_keyword_blocks.sort(key=lambda x: x['y'])
            best_date_block = date_keyword_blocks[0]['block']
            keyword_y = best_date_block.get('y', 0)
            
            text = best_date_block.get('text', '')
            date_patterns = [
                r'(\d{4})年(\d{1,2})月(\d{1,2})日',
                r'(\d{4})-(\d{1,2})-(\d{1,2})',
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, text)
                if match:
                    try:
                        year = int(match.group(1))
                        month = int(match.group(2))
                        day = int(match.group(3))
                        if self._is_valid_year(year) and self._is_valid_month(month) and self._is_valid_day(day):
                            self.invoice.invoice_date = f"{year}年{month:02d}月{day:02d}日"
                            return
                    except:
                        pass
            
            nearby_dates = []
            for dt in self.all_valid_dates:
                if abs(dt['y'] - keyword_y) < 1000:
                    nearby_dates.append(dt)
            
            if nearby_dates:
                nearby_dates.sort(key=lambda d: abs(d['y'] - keyword_y))
                self.invoice.invoice_date = nearby_dates[0]['value']
                return
        
        if self.all_valid_dates:
            self.invoice.invoice_date = self.all_valid_dates[0]['value']

    def _extract_buyer_info(self):
        if self.all_company_names:
            if self.buyer_section_y is not None:
                nearby_names = []
                for cn in self.all_company_names:
                    if abs(cn['y'] - self.buyer_section_y) < 1000:
                        nearby_names.append(cn)
                
                if nearby_names:
                    nearby_names.sort(key=lambda n: abs(n['y'] - self.buyer_section_y))
                    self.invoice.buyer_name = nearby_names[0]['value']
                else:
                    self.invoice.buyer_name = self.all_company_names[0]['value']
            else:
                name_keywords = ['名称', '名称：', '名祢', '名祢：']
                name_keyword_blocks = []
                
                for block in self.all_text_blocks:
                    text = block.get('text', '')
                    y = block.get('y', 0)
                    if FuzzyMatcher.contains_keyword(text, name_keywords, 0.3):
                        name_keyword_blocks.append({'block': block, 'y': y})
                
                if name_keyword_blocks:
                    name_keyword_blocks.sort(key=lambda x: x['y'])
                    name_y = name_keyword_blocks[0]['y']
                    
                    nearby_names = []
                    for cn in self.all_company_names:
                        if abs(cn['y'] - name_y) < 600:
                            nearby_names.append(cn)
                    
                    if nearby_names:
                        nearby_names.sort(key=lambda n: abs(n['y'] - name_y))
                        self.invoice.buyer_name = nearby_names[0]['value']
                
                if self.invoice.buyer_name is None:
                    self.invoice.buyer_name = self.all_company_names[0]['value']
        
        if self.all_tax_ids:
            tax_keywords = ['纳税人识别号', '税号', '统一社会信用代码', '纳税人识别号：', '识别号']
            tax_keyword_blocks = []
            
            for block in self.all_text_blocks:
                text = block.get('text', '')
                y = block.get('y', 0)
                if FuzzyMatcher.contains_keyword(text, tax_keywords, 0.3):
                    tax_keyword_blocks.append({'block': block, 'y': y})
            
            if tax_keyword_blocks:
                tax_keyword_blocks.sort(key=lambda x: x['y'])
                tax_y = tax_keyword_blocks[0]['y']
                
                nearby_taxes = []
                for tid in self.all_tax_ids:
                    if abs(tid['y'] - tax_y) < 1000:
                        nearby_taxes.append(tid)
                
                if nearby_taxes:
                    nearby_taxes.sort(key=lambda t: (-t.get('confidence', 0), abs(t['y'] - tax_y)))
                    self.invoice.buyer_tax_id = nearby_taxes[0]['value']
            else:
                if self.all_tax_ids:
                    sorted_taxes = sorted(self.all_tax_ids, key=lambda t: -t.get('confidence', 0))
                    self.invoice.buyer_tax_id = sorted_taxes[0]['value']
        else:
            tax_keywords = ['纳税人识别号', '税号', '统一社会信用代码', '纳税人识别号：', '识别号']
            tax_keyword_blocks = []
            
            for block in self.all_text_blocks:
                text = block.get('text', '')
                y = block.get('y', 0)
                if FuzzyMatcher.contains_keyword(text, tax_keywords, 0.3):
                    tax_keyword_blocks.append({'block': block, 'y': y})
            
            if tax_keyword_blocks:
                tax_keyword_blocks.sort(key=lambda x: x['y'])
                tax_y = tax_keyword_blocks[0]['y']
                
                for block in self.all_text_blocks:
                    if abs(block.get('y', 0) - tax_y) < 800:
                        text = block.get('text', '')
                        tax_matches = re.findall(r'[A-Za-z0-9]{15,20}', text)
                        for tm in tax_matches:
                            tm_upper = tm.upper()
                            if 15 <= len(tm_upper) <= 20:
                                self.invoice.buyer_tax_id = tm_upper
                                return

    def _find_nearby_amount(self, keyword_y: float, exclude_value: Optional[float] = None) -> Optional[Dict]:
        nearby_amounts = []
        for amt in self.all_amount_values:
            if exclude_value is not None and abs(amt['value'] - exclude_value) < 0.01:
                continue
            if abs(amt['y'] - keyword_y) < 500:
                nearby_amounts.append(amt)
        
        if nearby_amounts:
            nearby_amounts.sort(key=lambda a: abs(a['y'] - keyword_y))
            return nearby_amounts[0]
        return None

    def _extract_amounts(self):
        if not self.all_amount_values:
            return
        
        sorted_amounts = sorted(self.all_amount_values, key=lambda a: a['value'], reverse=True)
        
        amount_keyword_y = None
        tax_keyword_y = None
        total_keyword_y = None
        
        for block in self.all_text_blocks:
            text = block.get('text', '')
            y = block.get('y', 0)
            
            if FuzzyMatcher.fuzzy_contains(text, ['金额', '金额合计', '合计金额'], 0.3):
                if not FuzzyMatcher.fuzzy_contains(text, ['税额', '价税'], 0.3):
                    if amount_keyword_y is None or y < amount_keyword_y:
                        amount_keyword_y = y
            
            if FuzzyMatcher.fuzzy_contains(text, ['税额', '税额合计', '合计税额'], 0.3):
                if tax_keyword_y is None or y < tax_keyword_y:
                    tax_keyword_y = y
            
            if FuzzyMatcher.fuzzy_contains(text, ['价税合计'], 0.3):
                if total_keyword_y is None or y < total_keyword_y:
                    total_keyword_y = y
        
        amount_with_kw = [a for a in self.all_amount_values if a['has_amount_keyword']]
        tax_with_kw = [a for a in self.all_amount_values if a['has_tax_keyword']]
        total_with_kw = [a for a in self.all_amount_values if a['has_total_keyword']]
        
        amount_with_kw.sort(key=lambda a: a['value'], reverse=True)
        tax_with_kw.sort(key=lambda a: a['value'])
        total_with_kw.sort(key=lambda a: a['value'], reverse=True)
        
        inferred_amount = None
        inferred_tax = None
        inferred_total = None
        
        if total_with_kw:
            inferred_total = total_with_kw[0]['value']
        
        if amount_with_kw:
            inferred_amount = amount_with_kw[0]['value']
        elif amount_keyword_y is not None:
            nearby = self._find_nearby_amount(amount_keyword_y)
            if nearby:
                inferred_amount = nearby['value']
        
        if tax_with_kw:
            inferred_tax = tax_with_kw[0]['value']
        elif tax_keyword_y is not None:
            nearby = self._find_nearby_amount(tax_keyword_y, inferred_amount)
            if nearby:
                inferred_tax = nearby['value']
        
        if len(sorted_amounts) == 3:
            largest = sorted_amounts[0]['value']
            middle = sorted_amounts[1]['value']
            smallest = sorted_amounts[2]['value']
            
            if inferred_total is None:
                if abs(middle + smallest - largest) < 1.0:
                    inferred_total = largest
                else:
                    inferred_total = largest
            
            if inferred_amount is None:
                if abs(middle + smallest - largest) < 1.0:
                    inferred_amount = middle
                    if inferred_tax is None:
                        inferred_tax = smallest
                else:
                    inferred_amount = middle
            
            if inferred_tax is None:
                if smallest != inferred_amount:
                    inferred_tax = smallest
        
        elif len(sorted_amounts) == 2:
            larger = sorted_amounts[0]['value']
            smaller = sorted_amounts[1]['value']
            
            if inferred_total is not None:
                if abs(inferred_total - larger) < 1.0:
                    if inferred_tax is not None:
                        calculated_amount = inferred_total - inferred_tax
                        if calculated_amount > 0:
                            inferred_amount = calculated_amount
                    elif inferred_amount is not None:
                        calculated_tax = inferred_total - inferred_amount
                        if calculated_tax > 0:
                            inferred_tax = calculated_tax
                    else:
                        inferred_tax = smaller
                        calculated_amount = inferred_total - inferred_tax
                        if calculated_amount > 0:
                            inferred_amount = calculated_amount
                elif abs(inferred_total - smaller) < 1.0:
                    if inferred_tax is not None:
                        calculated_amount = inferred_total - inferred_tax
                        if calculated_amount > 0:
                            inferred_amount = calculated_amount
                    elif inferred_amount is not None:
                        calculated_tax = inferred_total - inferred_amount
                        if calculated_tax > 0:
                            inferred_tax = calculated_tax
                    else:
                        inferred_tax = larger
                        calculated_amount = inferred_total - inferred_tax
                        if calculated_amount > 0:
                            inferred_amount = calculated_amount
            else:
                if inferred_amount is None:
                    inferred_amount = larger
                if inferred_tax is None and smaller != inferred_amount:
                    inferred_tax = smaller
        
        elif len(sorted_amounts) == 1:
            if inferred_amount is None and inferred_tax is None:
                inferred_amount = sorted_amounts[0]['value']
        
        if inferred_amount is not None:
            self.invoice.amount_total = inferred_amount
        
        if inferred_tax is not None:
            self.invoice.tax_total = inferred_tax
        
        if self.invoice.amount_total is not None and self.invoice.tax_total is not None:
            if self.invoice.amount_total < self.invoice.tax_total:
                temp = self.invoice.amount_total
                self.invoice.amount_total = self.invoice.tax_total
                self.invoice.tax_total = temp

    def _validate_and_adjust(self):
        if self.invoice.invoice_code is not None:
            code_len = len(self.invoice.invoice_code)
            if code_len < 10 or code_len > 14:
                self.invoice.validation_errors.append(f"发票代码长度异常: {code_len}位")
        
        if self.invoice.invoice_number is not None:
            num_len = len(self.invoice.invoice_number)
            if num_len < 7 or num_len > 10:
                self.invoice.validation_errors.append(f"发票号码长度异常: {num_len}位")
        
        if self.invoice.buyer_tax_id is not None:
            tax_len = len(self.invoice.buyer_tax_id)
            if tax_len < 15 or tax_len > 20:
                self.invoice.validation_errors.append(f"税号长度异常: {tax_len}位")
    
    def _calculate_confidence(self) -> float:
        self._validate_and_adjust()
        
        filled_fields = 0
        total_fields = 7
        confidence_penalty = 0.0
        
        fields = ['invoice_code', 'invoice_number', 'invoice_date', 
                  'buyer_name', 'buyer_tax_id', 'amount_total', 'tax_total']
        
        for field in fields:
            if getattr(self.invoice, field) is not None:
                filled_fields += 1
        
        if self.invoice.invoice_code is not None:
            code_len = len(self.invoice.invoice_code)
            if code_len == 12:
                confidence_penalty -= 0.0
            elif 10 <= code_len <= 14:
                confidence_penalty -= 0.05
            else:
                confidence_penalty -= 0.15
        
        if self.invoice.invoice_number is not None:
            num_len = len(self.invoice.invoice_number)
            if num_len == 8:
                confidence_penalty -= 0.0
            elif 7 <= num_len <= 10:
                confidence_penalty -= 0.05
            else:
                confidence_penalty -= 0.15
        
        if self.invoice.buyer_tax_id is not None:
            tax_len = len(self.invoice.buyer_tax_id)
            if tax_len == 18:
                confidence_penalty -= 0.0
            elif 15 <= tax_len <= 20:
                confidence_penalty -= 0.05
            else:
                confidence_penalty -= 0.15
        
        field_ratio = filled_fields / total_fields
        
        final_confidence = field_ratio * 0.9 + 0.1 + confidence_penalty
        final_confidence = max(0.1, min(0.99, final_confidence))
        
        return final_confidence


CoordinateBasedParser = SmartInvoiceParser
