import json
from openai import OpenAI

def generate_plan(api_key, base_url, user_demand, optimized_route, model_id):
    client = OpenAI(api_key=api_key, base_url=base_url)
    route_names = [poi["name"] for poi in optimized_route]
    
    system_prompt = f"""
    你是一个极其专业的个人旅游规划师。
    
    【输入参数】
    路线: 从【{user_demand['origin']}】出发，前往【{user_demand['destination']}】
    景点数据: {route_names}
    天气: {user_demand['weather']} | 日期: {user_demand['start_date']} | 天数: {user_demand['days']}天
    总预算: {user_demand['budget']}元 | 人员: {user_demand['companions']} | 体力: {user_demand['pace']}
    游玩风格: {user_demand['style']} | 大交通/住宿偏好: {user_demand['transport']} / {user_demand['stay']}
    特殊要求: {user_demand['special_requirements']}
    
    【核心任务要求】
    1. 大交通联动：根据出发地到目的地的距离与【{user_demand['transport']}】偏好，精准预估跨城交通费用，并在Day 1安排抵达接站，最后一天安排返程预警。
    2. 专属定制标题：结合城市特征和人员构成起名。
    3. Plan B机制：每个活动必须提供轻量级 plan_b。
    4. 气象预警与清单：结合天气生成 weather_tips 和 packing_list。
    5. 本地应急：提供3条应急预案。
    
    【输出格式】严格返回纯净JSON：
    {{
      "title": "专属旅行计划",
      "weather_tips": "天气情况与穿衣指南",
      "travel_warning": "针对日期的预警",
      "emergency_info": ["应急信息1", "应急信息2", "应急信息3"],
      "budget_split": {{ "交通": 0, "住宿": 0, "餐饮": 0, "门票": 0, "其他": 0 }},
      "packing_list": ["物品1"],
      "days": [
        {{
          "day": 1,
          "theme": "单日主题",
          "activities": [
            {{
              "time": "09:00",
              "location": "地点或交通枢纽",
              "cost": 100,
              "execution_detail": "执行建议",
              "plan_b": "备选方案"
            }}
          ]
        }}
      ]
    }}
    """

    try:
        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "请严格按 JSON 格式返回规划方案。"}
            ]
        )
        result_text = response.choices[0].message.content
        result_text = result_text.replace("```json", "").replace("```", "").strip()
        return json.loads(result_text)
    except Exception as e:
        return {"error": f"大模型接口异常: {str(e)}"}