import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from router import RouteOptimizer
from llm_generator import generate_plan

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 请填入你的真实密钥 ---
AMAP_KEY = "28f18fce7d7a0f21fe87a0b760159e05" 
LLM_API_KEY = "ark-7b30c4a4-02b2-4401-99a7-139a314c8ab2-fd46f"
LLM_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
DOUBAO_MODEL_ID = "ep-20260418172955-ppfmr"

class TravelRequest(BaseModel):
    origin: str = ""                  # 【新增】出发地
    destination: str
    start_date: str
    days: int
    total_budget: int = 2000          
    companions: str = "独自旅行"       
    pace: str = "适中(日行万步)"        
    travel_style: str = "休闲度假"    
    transport_pref: str = "高铁/火车" 
    stay_pref: str = "舒适型酒店"     
    special_requirements: str = ""

def get_dynamic_pois(city: str, amap_key: str):
    url = f"https://restapi.amap.com/v3/place/text?keywords=风景名胜|遗址|特色街区&city={city}&offset=6&page=1&output=json&key={amap_key}"
    try:
        res = requests.get(url).json()
        pois = []
        if res.get("status") == "1":
            for item in res.get("pois", []):
                pois.append({
                    "name": item["name"],
                    "coordinates": item["location"],
                    "tags": [item.get("type", "景点")],
                    "elevation_m": 400
                })
        return pois
    except Exception as e:
        return []

def get_weather_forecast(city: str, amap_key: str):
    try:
        geo_url = f"https://restapi.amap.com/v3/geocode/geo?address={city}&key={amap_key}"
        geo_res = requests.get(geo_url).json()
        if geo_res.get("status") == "1" and geo_res.get("geocodes"):
            adcode = geo_res["geocodes"][0]["adcode"]
            weather_url = f"https://restapi.amap.com/v3/weather/weatherInfo?city={adcode}&key={amap_key}&extensions=all"
            weather_res = requests.get(weather_url).json()
            if weather_res.get("status") == "1" and weather_res.get("forecasts"):
                casts = weather_res["forecasts"][0]["casts"]
                weather_info = [f"{c['date']}: {c['dayweather']}, {c['nighttemp']}~{c['daytemp']}℃" for c in casts]
                return " | ".join(weather_info)
    except Exception as e:
        pass
    return "未知"

@app.post("/api/plan")
async def create_plan(req: TravelRequest):
    city_pois = get_dynamic_pois(req.destination, AMAP_KEY)
    if not city_pois:
        return {"error": f"未能检索到【{req.destination}】的相关数据。"}
        
    weather_data = get_weather_forecast(req.destination, AMAP_KEY)
    optimizer = RouteOptimizer(amap_key=AMAP_KEY)
    optimized_pois = optimizer.optimize_route(city_pois)

    user_demand = {
        "origin": req.origin,         # 【新增】传给大模型
        "destination": req.destination,
        "start_date": req.start_date,
        "weather": weather_data,
        "days": req.days,
        "budget": req.total_budget,
        "companions": req.companions, 
        "pace": req.pace,             
        "style": req.travel_style, 
        "transport": req.transport_pref,
        "stay": req.stay_pref,
        "special_requirements": req.special_requirements
    }
    
    plan = generate_plan(LLM_API_KEY, LLM_BASE_URL, user_demand, optimized_pois, DOUBAO_MODEL_ID)
    if "error" not in plan:
        plan["raw_pois"] = optimized_pois
    return plan