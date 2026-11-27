import time
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

FEATURES = ["time_index", "month_number", "month_sin", "month_cos", "lag_1", "lag_2"]

def _series(sales_rows):
    df = pd.DataFrame([dict(r) for r in sales_rows])
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    df["month"] = df["sale_date"].dt.to_period("M").dt.to_timestamp()
    s = df.groupby("month")["quantity"].sum().sort_index()
    return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="MS"), fill_value=0).astype(float)

def _metrics(y, pred):
    y=np.asarray(y,dtype=float); pred=np.maximum(0,np.asarray(pred,dtype=float))
    mae=float(mean_absolute_error(y,pred))
    rmse=float(np.sqrt(mean_squared_error(y,pred)))
    nz=y!=0
    mape=float(np.mean(np.abs((y[nz]-pred[nz])/y[nz]))*100) if nz.any() else None
    return mae,rmse,mape

def evaluate_trial(sales_rows, params):
    """Train custom RF and compare with two baselines on the same chronological holdout."""
    started=time.perf_counter()
    if not sales_rows:
        raise ValueError("Chưa có dữ liệu bán hàng cho sản phẩm này.")
    monthly=_series(sales_rows)
    if len(monthly)<9:
        raise ValueError("Cần ít nhất 9 tháng dữ liệu bán hàng để chia train/test theo thời gian.")
    d=pd.DataFrame({"y":monthly.values})
    d["time_index"]=np.arange(len(d)); d["month_number"]=monthly.index.month
    d["month_sin"]=np.sin(2*np.pi*d["month_number"]/12)
    d["month_cos"]=np.cos(2*np.pi*d["month_number"]/12)
    d["lag_1"]=d["y"].shift(1); d["lag_2"]=d["y"].shift(2)
    d=d.dropna().reset_index(drop=True)
    # Phần cuối chuỗi là test; các lần chạy dùng đúng cùng một phép chia.
    split=max(5,int(len(d)*0.8))
    if len(d)-split<1: split=len(d)-1
    train,test=d.iloc[:split],d.iloc[split:]
    model=RandomForestRegressor(
        n_estimators=int(params["n_estimators"]),
        max_depth=None if params["max_depth"] in (None,"None","") else int(params["max_depth"]),
        min_samples_split=int(params["min_samples_split"]),
        min_samples_leaf=int(params["min_samples_leaf"]),
        random_state=42,n_jobs=-1
    )
    model.fit(train[FEATURES],train["y"])
    pred=model.predict(test[FEATURES])
    mae,rmse,mape=_metrics(test["y"],pred)
    mean_pred=np.full(len(test),float(train["y"].mean()))
    naive_pred=test["lag_1"].to_numpy()
    mean_mae,mean_rmse,mean_mape=_metrics(test["y"],mean_pred)
    naive_mae,naive_rmse,naive_mape=_metrics(test["y"],naive_pred)
    elapsed=time.perf_counter()-started
    return {
        "mae":mae,"rmse":rmse,"mape":mape,"runtime":elapsed,
        "baseline_mean_mae":mean_mae,"baseline_mean_rmse":mean_rmse,"baseline_mean_mape":mean_mape,
        "baseline_naive_mae":naive_mae,"baseline_naive_rmse":naive_rmse,"baseline_naive_mape":naive_mape,
        "train_rows":len(train),"test_rows":len(test),"months":len(monthly)
    }
