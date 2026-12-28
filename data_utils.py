import numpy as np
import pandas as pd

SPLIT_DATE = '2013-03-01'
WIND = ['velocity_100m', 'velocity_10m', 'velocity_100m^2', 'velocity_100m^3', 'velocity_10m^2', 'velocity_10m^3']
# No 1- or 2-hour lag: India's grid code (IEGC 2023) needs 75 to 105 minutes' notice
# to change a promise, so the newest full hour a farm can use is 3 hours back.
LAGS = {'3_hours_ago': 3, '4_hours_ago': 4, '5_hours_ago': 5}
# Forecast speed at 100 m for the hours around the one being promised.
# Looking ahead is fine here: these are forecasts, so they are known in advance.
NEARBY = {'f_minus2': 2, 'f_minus1': 1, 'f_plus1': -1, 'f_plus2': -2}
DIRECTION = ['U100', 'V100', 'U10', 'V10']
FEATURES = WIND + list(LAGS) + list(NEARBY) + DIRECTION   # 17 features


def prepare_data(farm):
    df = pd.read_csv(farm)
    df['TIMESTAMP'] = pd.to_datetime(df['TIMESTAMP'])
    df['velocity_100m'] = np.sqrt(df['V100']**2 + df['U100']**2)
    df['velocity_10m'] = np.sqrt(df['V10']**2 + df['U10']**2)
    df['velocity_100m^2'] = df['velocity_100m']**2
    df['velocity_100m^3'] = df['velocity_100m']**3
    df['velocity_10m^2'] = df['velocity_10m']**2
    df['velocity_10m^3'] = df['velocity_10m']**3

    # Order matters: sort, then shift, then drop. If rows were dropped first,
    # "two rows up" would no longer always mean "two hours ago".
    df = df.sort_values('TIMESTAMP').reset_index(drop=True)
    for name, hours in LAGS.items():
        df[name] = df['TARGETVAR'].shift(hours)
    for name, hours in NEARBY.items():
        df[name] = df['velocity_100m'].shift(hours)

    before = len(df)
    df = df.dropna(subset=FEATURES + ['TARGETVAR'])
    print(f'{farm}: dropped {before - len(df)} rows with missing values')
    return df


def split_data(df):
    # Split by date, not randomly, so the model never learns from the future.
    train = df[df['TIMESTAMP'] < SPLIT_DATE].copy()
    test = df[df['TIMESTAMP'] >= SPLIT_DATE].copy()
    return train, test


def fine(x):
    # Share of full power lost: free up to 10%, a tenth of the part
    # from 10% to 15%, all of the part beyond 15%.
    x = abs(x)
    if x < 0.1:
        return 0
    elif x < 0.15:
        return (x - 0.1) * 0.1
    else:
        return 0.005 + (x - 0.15)


def calculate_loss(y_true, y_pred):
    # Total fine as a share of the energy produced.
    loss = (y_true - y_pred).apply(fine)
    return loss.mean() / y_true.mean() * 100
