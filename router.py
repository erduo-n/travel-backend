import json
import requests
import numpy as np
from itertools import permutations

class RouteOptimizer:
    def __init__(self, amap_key: str):
        self.amap_key = amap_key
        self.base_url = "https://restapi.amap.com/v3/direction/driving"

    def get_amap_distance(self, origin: str, destination: str) -> float:
        """调用高德API获取实际驾车距离(米)"""
        params = {
            "key": self.amap_key,
            "origin": origin,
            "destination": destination,
            "strategy": 0 # 0为速度优先
        }
        try:
            response = requests.get(self.base_url, params=params).json()
            if response["status"] == "1" and response["route"]["paths"]:
                return float(response["route"]["paths"][0]["distance"])
        except Exception as e:
            print(f"高德API调用失败: {e}")
        return 999999.0 # 失败返回极大值

    def optimize_route(self, pois: list, alpha=0.6, beta=0.4) -> list:
        """基于高程与实际路网的多目标路径优化算法"""
        n = len(pois)
        if n <= 1:
            return pois

        # 构建综合成本矩阵
        cost_matrix = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if i != j:
                    # 获取实际路网距离
                    dist = self.get_amap_distance(pois[i]["coordinates"], pois[j]["coordinates"])
                    # 计算高程落差惩罚 (仅对上坡惩罚)
                    elevation_diff = max(0, pois[j]["elevation_m"] - pois[i]["elevation_m"])
                    # 综合成本 C_ij
                    cost_matrix[i][j] = alpha * dist + beta * (elevation_diff * 100) # 将高程权重放大至与距离同量级

        # 暴力求解最优序列 (适用于每日规划景点数较少的情况，若节点多可换成模拟退火等启发式算法)
        min_cost = float('inf')
        best_order = []
        for order in permutations(range(n)):
            current_cost = 0
            for i in range(n - 1):
                current_cost += cost_matrix[order[i]][order[i+1]]
            if current_cost < min_cost:
                min_cost = current_cost
                best_order = order

        return [pois[i] for i in best_order]