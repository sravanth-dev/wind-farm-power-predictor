import numpy as np
import sklearn.metrics as metrics
from sklearn.linear_model import LinearRegression

from data_utils import FEATURES, calculate_loss, prepare_data, split_data


def LR_predict(train, df):
    model = LinearRegression()
    model.fit(train[FEATURES], train['TARGETVAR'])
    # A farm can't promise less than 0 or more than full power.
    return np.clip(model.predict(df[FEATURES]), 0, 1)


def LR():
    farm = 'Task15_W_Zone1.csv'
    train, test = split_data(prepare_data(farm))

    y_pred = LR_predict(train, test)

    mse = metrics.mean_squared_error(test['TARGETVAR'], y_pred)
    print(f'Mean Squared Error for {farm}: {mse}')
    print(f'Income lost % for {farm}: {calculate_loss(test["TARGETVAR"], y_pred)}')
    return y_pred


if __name__ == "__main__":
    LR()

# Farm 1 results:
#   Baseline (wind speed bins)                        14.65%
#   LR, forecast wind only                            14.07%
#   LR, plus output 3, 4 and 5 hours ago               8.43%
#   LR, plus wind direction and nearby forecasts       7.81%
