# Ứng dụng Flask: quản lý kho, ghi nhận bán hàng, dự báo và tối ưu.
from flask import Flask,render_template,request,redirect,url_for,flash
from datetime import datetime
import math
import database
from forecasting import forecast_monthly_demand
from optimizer import calculate_eoq,optimize_orders
from experiments import evaluate_trial
app=Flask(__name__)
app.secret_key="doi-khoa-nay-khi-dua-len-mang"  # Đổi khóa này trước khi triển khai công khai.
def products_all(): return database.query_all("SELECT * FROM products ORDER BY name")
@app.route("/")
def dashboard():
    products=products_all()
    total_units=sum(p["stock"] for p in products)
    value=sum(p["stock"]*p["unit_cost"] for p in products)
    sales=database.query_all("""SELECT s.sale_date,s.quantity,p.name product_name FROM sales s JOIN products p ON p.id=s.product_id ORDER BY s.sale_date DESC,s.id DESC LIMIT 8""")
    runs=database.query_all("SELECT * FROM optimization_runs ORDER BY id DESC LIMIT 1")
    return render_template("dashboard.html",products=products,total_products=len(products),total_units=total_units,inventory_value=value,recent_sales=sales,latest_run=runs[0] if runs else None,today=datetime.now().strftime("%Y-%m-%d"))
@app.route("/products/add",methods=["POST"])
def add_product():
    try:
        v=(request.form["name"].strip(),int(request.form["stock"]),float(request.form["unit_cost"]),float(request.form["order_cost"]),float(request.form["holding_cost"]),float(request.form["priority"]))
        if not v[0] or min(v[1:])<0: raise ValueError("Thông tin không hợp lệ.")
        database.execute("INSERT INTO products(name,stock,unit_cost,order_cost,holding_cost,priority) VALUES(?,?,?,?,?,?)",v)
        flash("Đã thêm sản phẩm.","success")
    except Exception as e: flash("Không thể thêm sản phẩm: "+str(e),"error")
    return redirect(url_for("dashboard"))
@app.route("/sales/add",methods=["POST"])
def add_sale():
    try:
        pid=int(request.form["product_id"]); qty=int(request.form["quantity"]); day=request.form["sale_date"]
        p=database.query_all("SELECT * FROM products WHERE id=?",(pid,))
        if not p or qty<=0: raise ValueError("Sản phẩm hoặc số lượng không hợp lệ.")
        if qty>p[0]["stock"]: raise ValueError("Số lượng bán lớn hơn tồn kho.")
        database.execute("INSERT INTO sales(product_id,sale_date,quantity) VALUES(?,?,?)",(pid,day,qty))
        database.execute("UPDATE products SET stock=stock-? WHERE id=?",(qty,pid))
        flash("Đã lưu giao dịch và cập nhật tồn kho.","success")
    except Exception as e: flash("Không thể ghi nhận: "+str(e),"error")
    return redirect(url_for("dashboard"))
@app.route("/optimize",methods=["POST"])
def optimize():
    try:
        budget=float(request.form["budget"])
        if budget<0: raise ValueError("Ngân sách không được âm.")
        prepared=[]
        for p in products_all():
            history=database.query_all("SELECT sale_date,quantity FROM sales WHERE product_id=? ORDER BY sale_date",(p["id"],))
            forecast=forecast_monthly_demand(history,3)
            eoq=calculate_eoq(forecast*12,p["order_cost"],p["holding_cost"])
            shortage=max(0,math.ceil(forecast)-p["stock"])
            prepared.append({"id":p["id"],"name":p["name"],"stock":p["stock"],"unit_cost":p["unit_cost"],"priority":p["priority"],"monthly_forecast":forecast,"eoq":eoq,"shortage":shortage})
        quantities=optimize_orders(prepared,budget)
        run_id=database.execute("INSERT INTO optimization_runs(created_at,budget,total_cost,note) VALUES(?,?,?,?)",(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),budget,0,"Random Forest + EOQ + Linear Programming"))
        rows=[]; total=0
        for p,q in zip(prepared,quantities):
            cost=q*p["unit_cost"]; total+=cost
            database.execute("""INSERT INTO optimization_items(run_id,product_id,forecast_monthly,eoq,shortage,recommended_order,estimated_purchase_cost) VALUES(?,?,?,?,?,?,?)""",(run_id,p["id"],p["monthly_forecast"],p["eoq"],p["shortage"],q,cost))
            rows.append({**p,"recommended_order":q,"purchase_cost":cost})
        database.execute("UPDATE optimization_runs SET total_cost=? WHERE id=?",(total,run_id))
        return render_template("results.html",results=rows,budget=budget,total_purchase_cost=total,remaining_budget=max(0,budget-total),run_time=datetime.now().strftime("%d/%m/%Y %H:%M"))
    except Exception as e:
        flash("Không thể tối ưu: "+str(e),"error"); return redirect(url_for("dashboard"))

@app.route("/experiments",methods=["GET","POST"])
def experiments():
    products=products_all()
    if request.method=="POST":
        try:
            pid=int(request.form["product_id"])
            selected=database.query_all("SELECT * FROM products WHERE id=?",(pid,))
            if not selected: raise ValueError("Không tìm thấy sản phẩm.")
            params={"n_estimators":int(request.form["n_estimators"]),"max_depth":request.form["max_depth"].strip() or "None","min_samples_split":int(request.form["min_samples_split"]),"min_samples_leaf":int(request.form["min_samples_leaf"])}
            if params["n_estimators"]<1 or params["min_samples_split"]<2 or params["min_samples_leaf"]<1: raise ValueError("Tham số không hợp lệ.")
            if params["max_depth"]!="None" and int(params["max_depth"])<1: raise ValueError("max_depth phải là số dương hoặc None.")
            history=database.query_all("SELECT sale_date,quantity FROM sales WHERE product_id=? ORDER BY sale_date",(pid,))
            m=evaluate_trial(history,params)
            database.execute("""INSERT INTO hyperparameter_trials(created_at,product_id,product_name,n_estimators,max_depth,min_samples_split,min_samples_leaf,mae,rmse,mape,runtime,baseline_mean_mae,baseline_naive_mae,train_rows,test_rows) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
             (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),pid,selected[0]["name"],params["n_estimators"],str(params["max_depth"]),params["min_samples_split"],params["min_samples_leaf"],m["mae"],m["rmse"],m["mape"],m["runtime"],m["baseline_mean_mae"],m["baseline_naive_mae"],m["train_rows"],m["test_rows"]))
            flash("Đã lưu lần thử nghiệm.","success")
            return redirect(url_for("experiments",product_id=pid))
        except Exception as e: flash("Không thể chạy thử nghiệm: "+str(e),"error")
    selected_id=request.args.get("product_id",type=int)
    trials=database.query_all("SELECT * FROM hyperparameter_trials WHERE product_id=? ORDER BY mae ASC,id ASC",(selected_id,)) if selected_id else database.query_all("SELECT * FROM hyperparameter_trials ORDER BY id DESC")
    return render_template("experiments.html",products=products,trials=trials,selected_id=selected_id,best=trials[0] if trials else None)

@app.route("/history")
def history():
    return render_template("history.html",runs=database.query_all("SELECT * FROM optimization_runs ORDER BY id DESC"))
@app.route("/history/<int:run_id>")
def history_detail(run_id):
    run=database.query_all("SELECT * FROM optimization_runs WHERE id=?",(run_id,))
    if not run: flash("Không tìm thấy lần tối ưu.","error"); return redirect(url_for("history"))
    items=database.query_all("""SELECT oi.*,p.name FROM optimization_items oi JOIN products p ON p.id=oi.product_id WHERE oi.run_id=? ORDER BY p.name""",(run_id,))
    return render_template("history_detail.html",run=run[0],items=items)
if __name__=="__main__":
    database.init_db()  # Tạo bảng và dữ liệu mẫu ở lần chạy đầu.
    app.run(host="127.0.0.1",port=5000,debug=True)
