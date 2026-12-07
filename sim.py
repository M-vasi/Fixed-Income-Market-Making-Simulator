import os
import random
import pandas as pd
from fredapi import Fred
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

fred = Fred(api_key=os.getenv('FRED_API_KEY'))

def get_date(prompt, min_date, max_date):
    while True:
        try:
            d = datetime.strptime(input(prompt).strip(), '%Y%m%d').date()
            if min_date <= d <= max_date: return str(d)
        except KeyboardInterrupt:
            exit()
        except ValueError: pass
        print(f"Error: Enter a valid date between {min_date} and {max_date} (YYYYMMDD).")

def grab_fred_data(start_date, end_date):
    try:
        dgs5 = fred.get_series('DGS5')
        dff = fred.get_series('DFF')
        df = pd.DataFrame({'DGS5': dgs5, 'DFF': dff}).dropna()
        df = df / 100
        df['Rate_Change'] = df['DGS5'].diff()
        df['Rolling_Std'] = df['Rate_Change'].rolling(window=20).std()
        df = df.dropna()
        baseline_std = 0.0005
        df['Volatility_Index'] = (df['Rolling_Std'] / baseline_std).clip(lower=0.5)
    except KeyboardInterrupt:
        exit()

    if start_date and end_date:
            df = df.loc[start_date:end_date]
    return df

def calculated_dv01(principle, coupon_payments, periodic_rate, t, interval):

    coupon_payments_interval = coupon_payments/interval
    periodic_rate_interval = periodic_rate/interval
    t_interval = t*interval

    sum = 0
    for i in range(1,t_interval):
        sum += (coupon_payments_interval)/((1+periodic_rate_interval)**i)
    sum += ((principle+coupon_payments_interval)/(1+periodic_rate_interval)**t_interval)  
    bond_price = sum

    sum = 0
    for i in range(1, t_interval):
        sum += ((i/2)*coupon_payments_interval)/((1+periodic_rate_interval)**i)
    sum += ((t_interval/2)*(principle+coupon_payments_interval))/((1+periodic_rate_interval)**t_interval)
    macaulay_duration = sum/bond_price
    modified_duration = macaulay_duration/(1+periodic_rate_interval)
    dv01 = bond_price*modified_duration*0.0001

    return dv01,bond_price

def quotes(dv01, bond_price, position_inventory, order_size, volatility_index):

    base_spread = 2*dv01*volatility_index   
    adjusted_spread = max(base_spread*(1+(order_size/5000)),0.20)
    skew_amount = position_inventory * 0.0005
    mid_quote = bond_price-skew_amount
    bid_price = mid_quote-(adjusted_spread/2)
    ask_price = mid_quote+(adjusted_spread/2)

    return bid_price,ask_price

def purchase(action, order_size, bid_price, ask_price, desk_cash, position_inventory, inventory_limit):

    if action == "buy":
        if -inventory_limit < (position_inventory-order_size):
            total_cost = order_size*ask_price
            desk_cash += total_cost
            position_inventory -= order_size

    elif action == "sell":
        if inventory_limit > (position_inventory+order_size):
            total_cost = order_size*bid_price
            desk_cash -= total_cost
            position_inventory += order_size

    return desk_cash, position_inventory

def repo_payments(negative_cash, repo_rate):
    borrowed_amount = abs(negative_cash)
    daily_repo_cost = (repo_rate/365)*borrowed_amount

    return daily_repo_cost

def calculated_equity(desk_cash, position_inventory, bond_price):
    inventory_value = position_inventory*bond_price
    equity = inventory_value+desk_cash

    return equity

def simulation(starting_cash, starting_inventory, df_market):

    if df_market.empty:
        print("Error: The specified date range returned no trading data. Please check your start and end dates.")
        return
    
    desk_cash = peak_equity = starting_cash
    position_inventory = starting_inventory
    inventory_limit = 500

    equity_history = []
    max_drawdown = 0

    for i, row in df_market.iterrows():
        date_sr = i.strftime('%Y-%m-%d')

        current_repo_rate = row['DFF']
        current_periodic_rate = row['DGS5']
        volatility_index = row['Volatility_Index']

        dv01, bond_price = calculated_dv01(1000,50,current_periodic_rate,5,2)

        bid_price, ask_price = quotes(dv01, bond_price, position_inventory, 100, volatility_index)
        daily_trades = int(random.randint(10, 50) * volatility_index)

        for j in range(daily_trades):
            action = random.choice(["buy","sell"])
            order_size = random.choice([50,100,200])
            bid_price, ask_price = quotes(dv01,bond_price,position_inventory,order_size, volatility_index)
            desk_cash, position_inventory = purchase(action, order_size, bid_price, ask_price, desk_cash, position_inventory, inventory_limit)

        daily_repo_cost = 0

        if desk_cash < 0:
            daily_repo_cost = repo_payments(desk_cash, current_repo_rate)
            desk_cash -= daily_repo_cost

        equity = calculated_equity(desk_cash, position_inventory, bond_price)
        equity_history.append(equity)

        if equity > peak_equity:
            peak_equity = equity
        drawdown = peak_equity - equity
        if drawdown > max_drawdown:
            max_drawdown = drawdown

    final_equity = equity_history[-1]
    total_pnl = final_equity-starting_cash
    return_pct = (total_pnl/starting_cash)*100

    print("=" * 50)
    print("       FIXED INCOME TRADING DESK PERFORMANCE REPORT")
    print("=" * 50)
    print(f"Date Range             : {df_market.index[0].strftime('%Y-%m-%d')} to {df_market.index[-1].strftime('%Y-%m-%d')}")
    print(f"Starting Capital       : ${starting_cash:,.2f}")
    print(f"Final Equity           : ${final_equity:,.2f}")
    print(f"Total Net PnL          : ${total_pnl:,.2f} ({return_pct:.2f}%)")
    print(f"Maximum Drawdown       : ${max_drawdown:,.2f}")
    print(f"Final Position Inv     : {position_inventory} bonds")
    print("=" * 50)

df_full = grab_fred_data(None,None)
while True:
    try:
        input_seed = (input("Seed (Leave Empty For No Seed): "))
        if input_seed == "":
            random.seed(None)
        else:
            try:
                random.seed(int(input_seed))
            except ValueError:
                print(f"Error: Leave blank or input an integer value.")
                continue
            except KeyboardInterrupt:
                exit()
            
        min_date = df_full.index.min().date()
        max_date = df_full.index.max().date()
        input_start_year = get_date("Start date between 1962-01-30 and 2026-12-03 (YYYYMMDD): ", min_date, max_date)
        input_end_year  = get_date("End date between 1962-01-30 and 2026-12-03 (YYYYMMDD): ", min_date, max_date)
        df_market = df_full.loc[input_start_year:input_end_year]

        simulation(100000, 0, df_market)
        repeat = input("Type '0' to close: ")
        if repeat == "0":
            break
    except KeyboardInterrupt:
        exit()