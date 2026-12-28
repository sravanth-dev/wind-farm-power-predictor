import numpy as np

import xgboost_model
from data_utils import calculate_loss
from linear_regression import LR_predict


def both_predict(train, df):
    # Both models learn from the same rows, then their promises are averaged.
    return (xgboost_model.XGB_predict(train, df) + LR_predict(train, df)) / 2


if __name__ == "__main__":
    losses = []
    for i in range(1, 11):
        train, validation, test = xgboost_model.split_data(xgboost_model.prepare_data(f'Task15_W_Zone{i}.csv'))
        y_pred = both_predict(train, validation)
        losses.append(calculate_loss(validation['TARGETVAR'], y_pred))
    print(f'Average of ten farms, validation: {np.mean(losses):.2f}%')
