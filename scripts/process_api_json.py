#!/usr/bin/env python3
"""
API JSON处理脚本 - 提取完整的1300个API详细信息
生成符合核心API详细分析模式的完整清单

处理文件：
1. AKShare_LLM_Reference.json (971个API)
2. tushare_apis_full.json (307个API)  
3. XtQuant_Final_Reference.json (22个API)
总计: 1300个API
"""

import json
import csv
import os
from typing import Dict, List, Any, Optional
from pathlib import Path

class APIProcessor:
    def __init__(self):
        self.base_path = Path(r"E:\AI\code_2\lianghua\lianghuakaifa\docs\三层DRY模块化规范\02_模块专用层\01_DATA_模块专用规范\数据源API")
        self.output_path = Path(r"E:\AI\code_2\lianghua\lianghuakaifa_v2\docs\06_工具配置文档\数据源配置")
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # Tushare 2000积分用户配置优势
        self.tushare_advantages = {
            "cost": "免费",
            "quality": "A级",
            "realtime": "A级", 
            "risk": "低风险",
            "reason_prefix": "用户有2000积分权限"
        }

    def load_json_file(self, file_path: Path) -> Optional[Dict]:
        """加载JSON文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载文件失败 {file_path}: {e}")
            return None

    def process_akshare_apis(self) -> List[Dict]:
        """处理AKShare API数据"""
        file_path = self.base_path / "akshare数据接口" / "AKShare_LLM_Reference.json"
        data = self.load_json_file(file_path)
        if not data:
            return []
            
        apis = []
        api_ref = data.get("akshare_api_reference", {})
        
        # 处理按分类组织的API
        categories = api_ref.get("apis_by_category", {})
        for category, api_list in categories.items():
            for api in api_list:
                processed_api = self.format_akshare_api(api, category)
                if processed_api:
                    apis.append(processed_api)
        
        print(f"处理AKShare API: {len(apis)}个")
        return apis

    def format_akshare_api(self, api: Dict, category: str) -> Dict:
        """格式化AKShare API为标准格式"""
        function_name = api.get("function", "").replace("ak.", "")
        description = api.get("description", "")
        
        # 构建参数示例
        params = api.get("input_parameters", [])
        param_example = self.build_param_example(params, "akshare")
        
        # 构建返回数据描述
        outputs = api.get("output_parameters", [])
        return_data = self.build_return_description(outputs)
        
        # 生成部署代码模板
        deploy_code = self.generate_akshare_deploy_code(function_name, params)
        
        # 确定优先级
        priority = self.determine_priority(description, category, "akshare")
        
        return {
            "数据类别": category,
            "数据项目": description,
            "首选数据源": "AKShare",
            "次选数据源": "Tushare", 
            "第三选择": "迅投QMT",
            "紧急备选": "Wind/东财Choice",
            "选择理由": f"AKShare免费开源，{description}数据完整，社区活跃",
            "量化交易适用性": self.get_quant_applicability(description, category),
            "成本评级": "A级(免费)",
            "数据质量评级": self.get_data_quality(category, "akshare"),
            "实时性评级": self.get_realtime_rating(category, "akshare"),
            "风险评级": "中等(依赖网络)",
            "优先级": priority,
            "具体接口名": f"ak.{function_name}",
            "参数示例": param_example,
            "返回数据": return_data,
            "部署代码模板": deploy_code,
            "错误处理": self.get_error_handling("akshare"),
            "缓存策略": self.get_cache_strategy(category),
            "备注说明": api.get("usage_limit", "") + " | " + api.get("data_source", "")
        }

    def process_tushare_apis(self) -> List[Dict]:
        """处理Tushare API数据"""
        file_path = self.base_path / "tushare数据接口" / "tushare_apis_full.json"
        data = self.load_json_file(file_path)
        if not data:
            return []
            
        apis = []
        for api in data:
            if isinstance(api, dict):
                processed_api = self.format_tushare_api(api)
                if processed_api:
                    apis.append(processed_api)
        
        print(f"处理Tushare API: {len(apis)}个")
        return apis

    def format_tushare_api(self, api: Dict) -> Dict:
        """格式化Tushare API为标准格式"""
        api_name = api.get("api_name", "")
        interface_name = api.get("interface_name", "")
        description = api.get("description", "")
        points_cost = api.get("points_cost", 0)
        
        # 构建参数示例
        params = api.get("parameters", [])
        param_example = self.build_param_example(params, "tushare")
        
        # 构建返回数据描述
        outputs = api.get("output_fields", [])
        return_data = self.build_return_description(outputs, "tushare")
        
        # 生成部署代码模板
        deploy_code = self.generate_tushare_deploy_code(interface_name, params)
        
        # 基于用户2000积分优势调整评级
        cost_rating = "A级(免费)" if points_cost <= 2000 else f"B级({points_cost}积分)"
        selection_reason = f"{self.tushare_advantages['reason_prefix']},{api_name}数据权威专业"
        
        # 确定数据类别
        category = self.infer_tushare_category(api_name, description)
        
        # 确定优先级
        priority = self.determine_priority(description, category, "tushare", points_cost)
        
        return {
            "数据类别": category,
            "数据项目": api_name,
            "首选数据源": "Tushare" if points_cost <= 2000 else "AKShare",
            "次选数据源": "AKShare" if points_cost <= 2000 else "Tushare",
            "第三选择": "迅投QMT",
            "紧急备选": "Wind/东财Choice",
            "选择理由": selection_reason,
            "量化交易适用性": self.get_quant_applicability(description, category),
            "成本评级": cost_rating,
            "数据质量评级": "A级(专业机构)",
            "实时性评级": self.get_realtime_rating(category, "tushare"),
            "风险评级": "低风险(稳定服务)",
            "优先级": priority,
            "具体接口名": f"pro.{interface_name}()" if interface_name else f"ts.{api_name}",
            "参数示例": param_example,
            "返回数据": return_data,
            "部署代码模板": deploy_code,
            "错误处理": self.get_error_handling("tushare"),
            "缓存策略": self.get_cache_strategy(category),
            "备注说明": f"积分要求:{points_cost} | {api.get('permission_level', '')}"
        }

    def process_xtquant_apis(self) -> List[Dict]:
        """处理迅投QMT API数据"""
        file_path = self.base_path / "迅投API文档" / "XtQuant_Final_Reference.json"
        data = self.load_json_file(file_path)
        if not data:
            return []
            
        apis = []
        api_ref = data.get("xtquant_api_reference", {})
        
        # 处理按模块组织的API
        modules = api_ref.get("apis_by_module", {})
        for module, api_list in modules.items():
            for api in api_list:
                processed_api = self.format_xtquant_api(api, module)
                if processed_api:
                    apis.append(processed_api)
        
        print(f"处理迅投QMT API: {len(apis)}个")
        return apis

    def format_xtquant_api(self, api: Dict, module: str) -> Dict:
        """格式化迅投QMT API为标准格式"""
        function_name = api.get("function_name", "")
        description = api.get("description", "")
        category = api.get("category", "")
        
        # 构建参数示例
        params = api.get("parameters", [])
        param_example = self.build_param_example(params, "xtquant")
        
        # 构建返回数据描述
        returns = api.get("returns", "")
        return_data = returns if returns else "详见API文档"
        
        # 生成部署代码模板
        deploy_code = self.generate_xtquant_deploy_code(function_name, params, module)
        
        # 确定数据类别
        data_category = f"{module}-{category}"
        
        # 确定优先级
        priority = self.determine_priority(description, category, "xtquant")
        
        return {
            "数据类别": data_category,
            "数据项目": f"{function_name}({description})" if description else function_name,
            "首选数据源": "迅投QMT",
            "次选数据源": "Tushare",
            "第三选择": "AKShare", 
            "紧急备选": "Wind/东财Choice",
            "选择理由": f"QMT实盘交易首选，{category}功能专业可靠",
            "量化交易适用性": self.get_quant_applicability_xtquant(category, module),
            "成本评级": "B级(需券商账户)",
            "数据质量评级": "A级(券商级)",
            "实时性评级": "A级(实时)" if "实时" in category else "B级",
            "风险评级": "低风险(券商保障)",
            "优先级": priority,
            "具体接口名": f"{module}.{function_name}",
            "参数示例": param_example,
            "返回数据": return_data,
            "部署代码模板": deploy_code,
            "错误处理": self.get_error_handling("xtquant"),
            "缓存策略": self.get_cache_strategy_xtquant(category),
            "备注说明": f"模块:{module} | {api.get('notes', '')}"
        }

    def build_param_example(self, params: List[Dict], source: str) -> str:
        """构建参数示例"""
        if not params:
            return "无参数"
            
        examples = []
        for param in params[:3]:  # 只取前3个参数作为示例
            name = param.get("name", "")
            param_type = param.get("type", "")
            desc = param.get("description", "")
            required = param.get("required", False)
            
            if source == "akshare":
                if "symbol" in name.lower():
                    examples.append(f'{name}="000001.SZ"')
                elif "date" in name.lower():
                    examples.append(f'{name}="20240101"')
                elif param_type == "str":
                    examples.append(f'{name}="{desc[:10]}"' if desc else f'{name}="示例值"')
                elif param_type in ["int", "float"]:
                    examples.append(f'{name}=100')
                else:
                    examples.append(f'{name}="参数值"')
                    
        return ", ".join(examples) if examples else "参见文档"

    def build_return_description(self, outputs: List[Dict], source: str = "akshare") -> str:
        """构建返回数据描述"""
        if not outputs:
            return "DataFrame格式数据"
            
        if source == "tushare":
            fields = []
            for output in outputs[:5]:  # 只取前5个字段
                name = output.get("name", "")
                desc = output.get("description", "")
                fields.append(f"{name}({desc})" if desc else name)
            return "DataFrame包含: " + ", ".join(fields)
        else:
            fields = []
            for output in outputs[:5]:
                name = output.get("name", "")
                desc = output.get("description", "")
                fields.append(f"{name}({desc})" if desc else name)
            return "DataFrame包含: " + ", ".join(fields) if fields else "DataFrame格式数据"

    def generate_akshare_deploy_code(self, function_name: str, params: List[Dict]) -> str:
        """生成AKShare部署代码模板"""
        param_str = ""
        if params:
            param_examples = []
            for param in params[:2]:  # 取前2个参数
                name = param.get("name", "")
                if "symbol" in name.lower():
                    param_examples.append(f'{name}="000001.SZ"')
                elif "date" in name.lower():
                    param_examples.append(f'{name}="20240101"')
                else:
                    param_examples.append(f'{name}="默认值"')
            param_str = ", ".join(param_examples)
            
        return f"""
import akshare as ak
try:
    data = ak.{function_name}({param_str})
    return data
except Exception as e:
    logger.error(f"AKShare API调用失败: {{e}}")
    return None
"""

    def generate_tushare_deploy_code(self, interface_name: str, params: List[Dict]) -> str:
        """生成Tushare部署代码模板"""
        if not interface_name:
            return "# Tushare接口名称未定义"
            
        return f"""
import tushare as ts
pro = ts.pro_api(token='your_token')
try:
    data = pro.{interface_name}(ts_code='000001.SZ')
    return data
except Exception as e:
    logger.error(f"Tushare API调用失败: {{e}}")
    return None
"""

    def generate_xtquant_deploy_code(self, function_name: str, params: List[Dict], module: str) -> str:
        """生成迅投QMT部署代码模板"""
        return f"""
from xtquant import {module.lower()}
try:
    result = {module.lower()}.{function_name}(参数)
    return result
except Exception as e:
    logger.error(f"迅投QMT API调用失败: {{e}}")
    return None
"""

    def determine_priority(self, description: str, category: str, source: str, points_cost: int = 0) -> str:
        """确定API优先级"""
        # P0级 - 核心交易数据
        if any(keyword in description.lower() + category.lower() for keyword in 
               ["股票", "实时", "行情", "交易", "下单", "持仓", "资产"]):
            return "P0"
            
        # P1级 - 重要分析数据  
        if any(keyword in description.lower() + category.lower() for keyword in
               ["财务", "基本面", "技术指标", "指数", "分红"]):
            return "P1"
            
        # P2级 - 辅助数据
        if any(keyword in description.lower() + category.lower() for keyword in
               ["宏观", "行业", "概念", "新闻"]):
            return "P2"
            
        # P3级 - 其他数据
        return "P3"

    def get_quant_applicability(self, description: str, category: str) -> str:
        """获取量化交易适用性评级"""
        if any(keyword in description.lower() + category.lower() for keyword in 
               ["股票", "行情", "交易", "实时"]):
            return "A级(核心必需)"
        elif any(keyword in description.lower() + category.lower() for keyword in
                 ["财务", "指数", "技术"]):
            return "B级(重要支撑)"
        else:
            return "C级(辅助参考)"

    def get_quant_applicability_xtquant(self, category: str, module: str) -> str:
        """获取迅投QMT量化交易适用性评级"""
        if "交易" in category or "下单" in category:
            return "A级(实盘必需)"
        elif "行情" in category or "数据" in category:
            return "A级(数据核心)"
        else:
            return "B级(功能支撑)"

    def get_data_quality(self, category: str, source: str) -> str:
        """获取数据质量评级"""
        if source == "tushare":
            return "A级(专业机构)"
        elif source == "xtquant":
            return "A级(券商级)"
        else:  # akshare
            if "股票" in category:
                return "A级(主流数据)"
            else:
                return "B级(开源数据)"

    def get_realtime_rating(self, category: str, source: str) -> str:
        """获取实时性评级"""
        if "实时" in category or "行情" in category:
            if source == "xtquant":
                return "A级(实时)"
            elif source == "tushare":
                return "B级(准实时)"
            else:
                return "C级(延迟)"
        else:
            return "B级(日级更新)"

    def get_error_handling(self, source: str) -> str:
        """获取错误处理策略"""
        strategies = {
            "akshare": "网络重试+数据验证+异常捕获",
            "tushare": "积分检查+限流控制+异常捕获", 
            "xtquant": "连接检查+状态验证+异常捕获"
        }
        return strategies.get(source, "标准异常处理")

    def get_cache_strategy(self, category: str) -> str:
        """获取缓存策略"""
        if "实时" in category:
            return "短期缓存(5分钟)"
        elif "日线" in category or "历史" in category:
            return "长期缓存(1天)"
        else:
            return "中期缓存(1小时)"

    def get_cache_strategy_xtquant(self, category: str) -> str:
        """获取迅投QMT缓存策略"""
        if "实时" in category:
            return "实时推送(无缓存)"
        elif "历史" in category:
            return "本地缓存(永久)"
        else:
            return "会话缓存(临时)"

    def infer_tushare_category(self, api_name: str, description: str) -> str:
        """推断Tushare API数据类别"""
        text = api_name.lower() + description.lower()
        
        if any(keyword in text for keyword in ["股票", "股价", "行情"]):
            return "股票数据"
        elif any(keyword in text for keyword in ["财务", "业绩", "利润"]):
            return "财务数据"  
        elif any(keyword in text for keyword in ["指数", "指标"]):
            return "指数数据"
        elif any(keyword in text for keyword in ["基金", "etf"]):
            return "基金数据"
        elif any(keyword in text for keyword in ["债券", "利率"]):
            return "债券数据"
        elif any(keyword in text for keyword in ["期货", "商品"]):
            return "期货数据"
        elif any(keyword in text for keyword in ["宏观", "经济"]):
            return "宏观数据"
        else:
            return "其他数据"

    def save_to_csv(self, apis: List[Dict], filename: str):
        """保存API数据到CSV文件"""
        output_file = self.output_path / filename
        
        if not apis:
            print(f"无API数据可保存到 {output_file}")
            return
            
        # 定义CSV字段顺序
        fieldnames = [
            "数据类别", "数据项目", "首选数据源", "次选数据源", "第三选择", "紧急备选",
            "选择理由", "量化交易适用性", "成本评级", "数据质量评级", "实时性评级", 
            "风险评级", "优先级", "具体接口名", "参数示例", "返回数据", 
            "部署代码模板", "错误处理", "缓存策略", "备注说明"
        ]
        
        try:
            with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for api in apis:
                    writer.writerow(api)
            
            print(f"成功保存 {len(apis)} 个API到 {output_file}")
            
        except Exception as e:
            print(f"保存CSV文件失败: {e}")

    def run(self):
        """运行完整的API处理流程"""
        print("开始处理API数据...")
        
        # 处理三个数据源
        akshare_apis = self.process_akshare_apis()
        tushare_apis = self.process_tushare_apis()  
        xtquant_apis = self.process_xtquant_apis()
        
        # 合并所有API
        all_apis = akshare_apis + tushare_apis + xtquant_apis
        
        print(f"\n总计处理API数量: {len(all_apis)}")
        print(f"- AKShare: {len(akshare_apis)} 个")
        print(f"- Tushare: {len(tushare_apis)} 个") 
        print(f"- 迅投QMT: {len(xtquant_apis)} 个")
        
        # 保存到CSV文件
        self.save_to_csv(all_apis, "完整1300个API详细分析清单.csv")
        
        # 按优先级分类保存
        self.save_apis_by_priority(all_apis)
        
        print("API处理完成!")
        return all_apis

    def save_apis_by_priority(self, apis: List[Dict]):
        """按优先级分类保存API"""
        priority_groups = {}
        
        for api in apis:
            priority = api.get("优先级", "P3")
            if priority not in priority_groups:
                priority_groups[priority] = []
            priority_groups[priority].append(api)
        
        for priority, api_group in priority_groups.items():
            filename = f"{priority}级_API详细清单_{len(api_group)}个.csv"
            self.save_to_csv(api_group, filename)
            print(f"保存{priority}级API: {len(api_group)}个")


if __name__ == "__main__":
    processor = APIProcessor()
    processor.run()