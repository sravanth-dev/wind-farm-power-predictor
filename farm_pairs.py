from itertools import combinations

import pandas as pd

# Keep this file in the same folder as the other scripts and the ten CSVs.
from combined_model import both_predict
from data_utils import fine, split_data
from linear_regression import LR_predict
from xgboost_model import prepare_data

PREDICT = both_predict   # LR + XGB. Use LR_predict for the LR result.

FARMS = list(range(1, 11))
CHOOSE_UNTIL = '2013-08-01'


def get_results(farm):
    # Train on the farm's past, then return its real output and its misses (actual - promise).
    train, test = split_data(prepare_data(farm))
    promise = PREDICT(train, test)
    actual = test['TARGETVAR'].set_axis(test['TIMESTAMP'])
    return actual, actual - promise


def pair_cost(a, b, errors):
    # Average the two misses first, because that is where they cancel. Then fine what is left.
    # Result: share of full power lost, per farm. pair_cost(a, a, errors) is farm a on its own.
    together = (errors[a] + errors[b]) / 2
    return together.dropna().apply(fine).mean()


def loss_percent(a, b, errors, output):
    # The pair's fine as a % of the energy the pair produced. Use a twice for one farm alone.
    both = (errors[a] + errors[b]).dropna().index   # hours both farms report
    produced = (output.loc[both, a].mean() + output.loc[both, b].mean()) / 2
    return pair_cost(a, b, errors) / produced * 100


def all_splits(farms):
    # Every way to put the farms into pairs. Pair the first farm with each other farm in turn,
    # then do the same with whoever is left.
    if not farms:
        yield []
        return
    first, rest = farms[0], farms[1:]
    for partner in rest:
        left = [f for f in rest if f != partner]
        for others in all_splits(left):
            yield [(first, partner)] + others


if __name__ == "__main__":
    results = {i: get_results(f'Task15_W_Zone{i}.csv') for i in FARMS}
    output = pd.DataFrame({i: r[0] for i, r in results.items()})
    errors = pd.DataFrame({i: r[1] for i, r in results.items()})

    before, after = errors.index < CHOOSE_UNTIL, errors.index >= CHOOSE_UNTIL

    # 1. Every possible pair, scored on the months after 1 August
    pairs = list(combinations(FARMS, 2))
    table = pd.DataFrame([{
        'pair': f'{a} + {b}',
        'alone %': (loss_percent(a, a, errors[after], output[after]) + loss_percent(b, b, errors[after], output[after])) / 2,
        'together %': loss_percent(a, b, errors[after], output[after]),
    } for a, b in pairs]).sort_values('together %')
    print(f'\nAll {len(pairs)} pairs, August-November (income lost)')
    print(table.round(2).to_string(index=False))

    # 2. Pick partners using ONLY the months before 1 August.
    #    Picking from the table above would be choosing with the answers in hand.
    cost = {p: pair_cost(*p, errors[before]) for p in pairs}
    splits = list(all_splits(FARMS))
    best = min(splits, key=lambda split: sum(cost[p] for p in split))
    print(f'\nBest of {len(splits)} splits, chosen on March-July: {best}')

    # 3. Each farm alone and with its chosen partner, on August-November
    partner = {a: b for a, b in best} | {b: a for a, b in best}
    farms = pd.DataFrame([{
        'farm': f,
        'partner': partner[f],
        'alone %': loss_percent(f, f, errors[after], output[after]),
        'with partner %': loss_percent(f, partner[f], errors[after], output[after]),
    } for f in FARMS])
    print('\nEach farm, August-November (income lost)')
    print(farms.round(2).to_string(index=False))

    alone = sum(pair_cost(f, f, errors[after]) for f in FARMS)
    together = sum(2 * pair_cost(a, b, errors[after]) for a, b in best)
    made = output[after].mean().sum()
    print(f'\nAll ten farms: {alone / made * 100:.2f}% alone, {together / made * 100:.2f}% with partners'
          f' ({(1 - together / alone) * 100:.0f}% less lost)')

# All ten farms, August-November (each model chooses its own pairs):
#   LR         6.61% alone, 2.53% with partners
#   LR + XGB   5.99% alone, 2.30% with partners
