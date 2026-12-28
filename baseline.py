import pandas as pd
import numpy as np

from data_utils import fine


def run(farm):
    df = pd.read_csv(farm)
    df['TIMESTAMP'] = pd.to_datetime(df['TIMESTAMP'])
    df['velocity_100m'] = np.sqrt(df['V100']**2 + df['U100']**2)
    df['velocity_10m'] = np.sqrt(df['V10']**2 + df['U10']**2)

    # Split by date, not randomly, so the model never learns from the future.
    df = df.sort_values('TIMESTAMP').reset_index(drop=True)
    train = df[df['TIMESTAMP'] < '2013-03-01'].copy()
    test = df[df['TIMESTAMP'] >= '2013-03-01'].copy()
    print('train:', train['TIMESTAMP'].min(), '->', train['TIMESTAMP'].max(), len(train), 'rows')
    print('test: ', test['TIMESTAMP'].min(), '->', test['TIMESTAMP'].max(), len(test), 'rows')

    train['v100_bin'], edges = pd.cut(train['velocity_100m'], bins=40, labels=False, retbins=True)
    bin_medians = train.groupby('v100_bin')['TARGETVAR'].median().reindex(range(40))
    # Empty training bins have no median; take the nearest bin's value instead
    bin_medians = bin_medians.ffill().bfill()

    # Open up the outer edges, so a test speed slower or faster than anything
    # seen in training still falls into the first or last bin instead of NaN
    edges[0], edges[-1] = -np.inf, np.inf

    # "Prediction": put each test speed into a train bin and look up that bin's train median
    test['v100_bin'] = pd.cut(test['velocity_100m'], bins=edges, labels=False)
    test['predicted'] = test['v100_bin'].map(bin_medians)

    df_final = pd.DataFrame({
        'TIMESTAMP': test['TIMESTAMP'],
        'velocity_100m': test['velocity_100m'],
        'bin': test['v100_bin'],
        'predicted_TARGETVAR': test['predicted'],
        'actual_TARGETVAR': test['TARGETVAR'],
    })

    df_final['error'] = df_final['actual_TARGETVAR'] - df_final['predicted_TARGETVAR']
    df_final['loss'] = df_final['error'].apply(fine)

    # rows with a missing actual TARGETVAR are skipped by mean()
    test_loss = (df_final['loss'].mean()/df_final['actual_TARGETVAR'].mean())*100
    print(f'{farm} test loss %:', test_loss)
    return df_final.set_index('TIMESTAMP')['error']

farms = ['Task15_W_Zone1.csv', 'Task15_W_Zone2.csv', 'Task15_W_Zone3.csv', 'Task15_W_Zone4.csv', 'Task15_W_Zone5.csv', 'Task15_W_Zone6.csv', 'Task15_W_Zone7.csv', 'Task15_W_Zone8.csv', 'Task15_W_Zone9.csv', 'Task15_W_Zone10.csv']
# pd.concat keeps each farm's TIMESTAMP index (np.array would throw it away)
# and lines the farms up row by row on the same timestamp
errors = pd.concat([run(farm) for farm in farms], axis=1,
                   keys=[f'farm {i}' for i in range(1, len(farms) + 1)])
errors = errors.reset_index()  # TIMESTAMP becomes a normal column
print(errors)

# Split the test errors at 1 Aug 2013: "choose" is before it, "score" is from it on
errors_choose = errors[errors['TIMESTAMP'] < '2013-08-01'].copy()
errors_score = errors[errors['TIMESTAMP'] >= '2013-08-01'].copy()
print('choose:', errors_choose['TIMESTAMP'].min(), '->', errors_choose['TIMESTAMP'].max(), len(errors_choose), 'rows')
print('score: ', errors_score['TIMESTAMP'].min(), '->', errors_score['TIMESTAMP'].max(), len(errors_score), 'rows')

# TIMESTAMP is dropped so only the farms are compared with each other
print(errors_choose.drop(columns='TIMESTAMP').corr().round(2))
print(errors_score.drop(columns='TIMESTAMP').corr().round(2))
