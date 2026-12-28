import numpy as np
from xgboost import XGBRegressor

import data_utils

SPLIT_DATE1 = '2012-11-01'
SPLIT_DATE2 = '2013-03-01'
Features = data_utils.FEATURES + ['Trend', 'Hour']


def prepare_data(farm):
    df = data_utils.prepare_data(farm)
    df['Hour'] = df['TIMESTAMP'].dt.hour
    df['Trend'] = df['3_hours_ago'] - df['4_hours_ago']
    return df


def split_data(df):
    # Split by date, not randomly, so the model never learns from the future.
    train = df[df['TIMESTAMP'] < SPLIT_DATE1].copy()
    validation = df[(df['TIMESTAMP'] >= SPLIT_DATE1) & (df['TIMESTAMP'] < SPLIT_DATE2)].copy()
    test = df[df['TIMESTAMP'] >= SPLIT_DATE2].copy()

    return train, validation, test


def XGB_predict(train, df):
    model = XGBRegressor(n_estimators=400, learning_rate=0.05, max_depth=3)
    model.fit(train[Features], train['TARGETVAR'])
    # A farm can't promise less than 0 or more than full power.
    return np.clip(model.predict(df[Features]), 0, 1)


def XGB():
    train, validation, test = split_data(prepare_data('Task15_W_Zone1.csv'))

    # Tune on validation. Test is only for the final score.
    y_pred = XGB_predict(train, validation)
    loss = data_utils.calculate_loss(validation['TARGETVAR'], y_pred)

    print(f'Validation loss={loss:.2f}%')
    return y_pred


if __name__ == "__main__":
    XGB()

# Farm 1 validation loss:
#   XGB, same features as LR      10.99%
#   with Hour                     10.44%
#   with Trend                    10.77%
#   with Hour and Trend           10.38%
#   LR + XGB (Hour and Trend)     10.28%
