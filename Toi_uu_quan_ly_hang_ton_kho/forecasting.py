# Dự báo nhu cầu bằng Random Forest Regression.
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
def forecast_monthly_demand(sales_rows,months_ahead=3):
    if not sales_rows: return 0.0
    df=pd.DataFrame([dict(r) for r in sales_rows])
    df["sale_date"]=pd.to_datetime(df["sale_date"])
    df["month"]=df["sale_date"].dt.to_period("M").dt.to_timestamp()
    monthly=df.groupby("month")["quantity"].sum().sort_index()
    monthly=monthly.reindex(pd.date_range(monthly.index.min(),monthly.index.max(),freq="MS"),fill_value=0).astype(float)
    if len(monthly)<4: return max(0.0,float(monthly.mean()))
    data=pd.DataFrame({"y":monthly.values})
    data["time_index"]=np.arange(len(data)); data["month_number"]=monthly.index.month
    data["month_sin"]=np.sin(2*np.pi*data["month_number"]/12)
    data["month_cos"]=np.cos(2*np.pi*data["month_number"]/12)
    data["lag_1"]=data["y"].shift(1); data["lag_2"]=data["y"].shift(2)
    data=data.dropna()
    cols=["time_index","month_number","month_sin","month_cos","lag_1","lag_2"]
    model=RandomForestRegressor(n_estimators=120,max_depth=5,random_state=42,min_samples_leaf=1)
    model.fit(data[cols],data["y"])
    history=list(monthly.values.astype(float)); preds=[]; last=len(monthly)-1
    for step in range(1,months_ahead+1):
        future=monthly.index[-1]+pd.DateOffset(months=step)
        l1=history[-1]; l2=history[-2] if len(history)>1 else l1
        row=pd.DataFrame([{"time_index":last+step,"month_number":future.month,
            "month_sin":np.sin(2*np.pi*future.month/12),"month_cos":np.cos(2*np.pi*future.month/12),
            "lag_1":l1,"lag_2":l2}])
        value=max(0.0,float(model.predict(row[cols])[0])); preds.append(value); history.append(value)
    return float(np.mean(preds))
