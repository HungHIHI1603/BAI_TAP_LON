# Công thức EOQ và tối ưu phân bổ ngân sách bằng Linear Programming.
import math
import numpy as np
from scipy.optimize import linprog
def calculate_eoq(annual_demand,ordering_cost,holding_cost):
    # EOQ = căn bậc hai của (2 * D * S) / H.
    if min(annual_demand,ordering_cost,holding_cost)<=0: return 0.0
    return math.sqrt((2*annual_demand*ordering_cost)/holding_cost)
def optimize_orders(products,budget):
    # x[i] là số lượng nhập thêm của sản phẩm i.
    if not products: return []
    # linprog giải bài toán MIN; đổi dấu để tối đa hóa số lượng được đáp ứng theo trọng số.
    objective=np.array([-float(p["priority"]) for p in products])
    costs=np.array([float(p["unit_cost"]) for p in products])
    bounds=[(0,max(0,int(p["shortage"]))) for p in products]
    result=linprog(c=objective,A_ub=np.array([costs]),b_ub=[max(0,float(budget))],bounds=bounds,method="highs")
    if not result.success: return [0 for _ in products]
    return [max(0,int(math.floor(x))) for x in result.x]
