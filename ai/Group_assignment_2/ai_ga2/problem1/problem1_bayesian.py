import random
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.parameter_estimator import DiscreteMLE, DiscreteBayesianEstimator

# Part A

edges = [('DayType', 'Occupancy'), ('Weather', 'AC'), ('Occupancy', 'AC'),
         ('Occupancy', 'ApplianceLoad'), ('AC', 'EnergyConsumption'),
         ('ApplianceLoad', 'EnergyConsumption')]
model = DiscreteBayesianNetwork(edges)

cpd_weather = TabularCPD('Weather', 3, [[0.5], [0.3], [0.2]],
                         state_names={'Weather': ['Hot', 'Mild', 'Cold']})
cpd_day = TabularCPD('DayType', 2, [[0.7], [0.3]],
                     state_names={'DayType': ['Weekday', 'Weekend']})
cpd_occ = TabularCPD('Occupancy', 2, [[0.45, 0.80], [0.55, 0.20]],
                     evidence=['DayType'], evidence_card=[2],
                     state_names={'Occupancy': ['High', 'Low'],
                                  'DayType': ['Weekday', 'Weekend']})
cpd_ac = TabularCPD('AC', 2,
                    [[0.90, 0.60, 0.40, 0.15, 0.10, 0.05],
                     [0.10, 0.40, 0.60, 0.85, 0.90, 0.95]],
                    evidence=['Weather', 'Occupancy'], evidence_card=[3, 2],
                    state_names={'AC': ['On', 'Off'],
                                 'Weather': ['Hot', 'Mild', 'Cold'],
                                 'Occupancy': ['High', 'Low']})
cpd_load = TabularCPD('ApplianceLoad', 2, [[0.75, 0.35], [0.25, 0.65]],
                      evidence=['Occupancy'], evidence_card=[2],
                      state_names={'ApplianceLoad': ['Heavy', 'Light'],
                                   'Occupancy': ['High', 'Low']})
cpd_energy = TabularCPD('EnergyConsumption', 2,
                        [[0.92, 0.68, 0.55, 0.12], [0.08, 0.32, 0.45, 0.88]],
                        evidence=['AC', 'ApplianceLoad'], evidence_card=[2, 2],
                        state_names={'EnergyConsumption': ['High', 'Low'],
                                     'AC': ['On', 'Off'],
                                     'ApplianceLoad': ['Heavy', 'Light']})
model.add_cpds(cpd_weather, cpd_day, cpd_occ, cpd_ac, cpd_load, cpd_energy)

print('model valid:', model.check_model())
for cpd in model.get_cpds():
    for col in cpd.get_values().T:
        assert abs(sum(col) - 1) < 1e-9
print('all CPT columns sum to 1')

pos = {'Weather': (0, 2), 'DayType': (2, 2), 'Occupancy': (2, 1),
       'AC': (0.5, 0.5), 'ApplianceLoad': (2.5, 0.5), 'EnergyConsumption': (1.5, -0.5)}
nx.draw(model, pos=pos, with_labels=True, node_size=2500, node_color='lightblue', font_size=8)
plt.savefig('bayesian_network.png')
plt.close()


def get_queries(m):
    inf = VariableElimination(m)
    q1 = inf.query(['EnergyConsumption'], show_progress=False).get_value(EnergyConsumption='High')
    q2 = inf.query(['EnergyConsumption'], evidence={'Weather': 'Hot'},
                   show_progress=False).get_value(EnergyConsumption='High')
    q3 = inf.query(['EnergyConsumption'], evidence={'DayType': 'Weekend'},
                   show_progress=False).get_value(EnergyConsumption='High')
    q4 = inf.query(['EnergyConsumption'], evidence={'Weather': 'Cold', 'Occupancy': 'High'},
                   show_progress=False).get_value(EnergyConsumption='High')
    q5 = inf.query(['Weather'], evidence={'EnergyConsumption': 'High'},
                   show_progress=False).get_value(Weather='Hot')
    q6 = inf.query(['AC'], evidence={'EnergyConsumption': 'High'},
                   show_progress=False).get_value(AC='On')
    q7 = inf.query(['AC'], evidence={'EnergyConsumption': 'High', 'ApplianceLoad': 'Heavy'},
                   show_progress=False).get_value(AC='On')
    return [q1, q2, q3, q4, q5, q6, q7]


expert = get_queries(model)
for i in range(7):
    print('Q' + str(i + 1), '=', round(expert[i], 4))

# Q1 by hand
p_occ_high = 0.7 * 0.45 + 0.3 * 0.80
p_occ_low = 1 - p_occ_high
print('P(Occ=High) =', p_occ_high, ' P(Occ=Low) =', p_occ_low)

# P(AC=On | Occupancy), summing over weather
ac_high = 0.5 * 0.90 + 0.3 * 0.40 + 0.2 * 0.10
ac_low = 0.5 * 0.60 + 0.3 * 0.15 + 0.2 * 0.05
print('P(AC=On | Occ=High) =', ac_high, ' P(AC=On | Occ=Low) =', ac_low)

# P(E=High | Occupancy), summing over AC and load
e_high = (ac_high * 0.75 * 0.92 + ac_high * 0.25 * 0.68 +
          (1 - ac_high) * 0.75 * 0.55 + (1 - ac_high) * 0.25 * 0.12)
e_low = (ac_low * 0.35 * 0.92 + ac_low * 0.65 * 0.68 +
         (1 - ac_low) * 0.35 * 0.55 + (1 - ac_low) * 0.65 * 0.12)
print('P(E=High | Occ=High) =', round(e_high, 4), ' P(E=High | Occ=Low) =', round(e_low, 4))
print('Q1 by hand =', round(p_occ_high * e_high + p_occ_low * e_low, 4), ' code =', round(expert[0], 4))

# Part B

inf = VariableElimination(model)
a = inf.query(['Weather'], show_progress=False).get_value(Weather='Hot')
b = inf.query(['Weather'], evidence={'DayType': 'Weekend'}, show_progress=False).get_value(Weather='Hot')
print('1. P(W=Hot) =', round(a, 4), ' P(W=Hot | D=Weekend) =', round(b, 4))

a = inf.query(['Weather'], evidence={'EnergyConsumption': 'High'}, show_progress=False).get_value(Weather='Hot')
b = inf.query(['Weather'], evidence={'EnergyConsumption': 'High', 'DayType': 'Weekend'},
              show_progress=False).get_value(Weather='Hot')
print('2. P(W=Hot | E=High) =', round(a, 4), ' P(W=Hot | E=High, D=Weekend) =', round(b, 4))

a = inf.query(['Weather'], evidence={'Occupancy': 'High'}, show_progress=False).get_value(Weather='Hot')
b = inf.query(['Weather'], evidence={'Occupancy': 'High', 'ApplianceLoad': 'Heavy'},
              show_progress=False).get_value(Weather='Hot')
print('3. P(W=Hot | O=High) =', round(a, 4), ' P(W=Hot | O=High, L=Heavy) =', round(b, 4))

# Part C

random.seed(42)
print('random seed = 42')


def pick(options, probs):
    r = random.random()
    total = 0
    for o, p in zip(options, probs):
        total += p
        if r < total:
            return o
    return options[-1]


p_ac_on = {('Hot', 'High'): 0.90, ('Hot', 'Low'): 0.60, ('Mild', 'High'): 0.40,
           ('Mild', 'Low'): 0.15, ('Cold', 'High'): 0.10, ('Cold', 'Low'): 0.05}
p_e_high = {('On', 'Heavy'): 0.92, ('On', 'Light'): 0.68,
            ('Off', 'Heavy'): 0.55, ('Off', 'Light'): 0.12}


def generate(n):
    import pandas as pd
    rows = []
    # topological order: Weather, DayType, Occupancy, AC, ApplianceLoad, EnergyConsumption
    for _ in range(n):
        w = pick(['Hot', 'Mild', 'Cold'], [0.5, 0.3, 0.2])
        d = pick(['Weekday', 'Weekend'], [0.7, 0.3])
        if d == 'Weekday':
            o = pick(['High', 'Low'], [0.45, 0.55])
        else:
            o = pick(['High', 'Low'], [0.80, 0.20])
        p = p_ac_on[(w, o)]
        ac = pick(['On', 'Off'], [p, 1 - p])
        if o == 'High':
            load = pick(['Heavy', 'Light'], [0.75, 0.25])
        else:
            load = pick(['Heavy', 'Light'], [0.35, 0.65])
        p = p_e_high[(ac, load)]
        e = pick(['High', 'Low'], [p, 1 - p])
        rows.append([w, d, o, ac, load, e])
    return pd.DataFrame(rows, columns=['Weather', 'DayType', 'Occupancy', 'AC',
                                       'ApplianceLoad', 'EnergyConsumption'])


sizes = [500, 5000, 20000]
datasets = []
for n in sizes:
    df = generate(n)
    datasets.append(df)
    print('\ndataset size', n)
    print(df['Weather'].value_counts() / n)
    print(df.groupby(['Weather', 'Occupancy']).size())

# Part D and E

mle_errors = []
bayes_errors = []
for n, df in zip(sizes, datasets):
    mle_model = DiscreteBayesianNetwork(edges)
    mle_model.fit(df, estimator=DiscreteMLE())
    bayes_model = DiscreteBayesianNetwork(edges)
    bayes_model.fit(df, estimator=DiscreteBayesianEstimator(prior_type='BDeu', equivalent_sample_size=10))

    print('\n---- dataset size', n, '----')
    print('P(AC=On | Weather, Occupancy)')
    print('Weather Occ    Expert  MLE     Bayesian')
    for w in ['Hot', 'Mild', 'Cold']:
        for o in ['High', 'Low']:
            x = model.get_cpds('AC').get_value(AC='On', Weather=w, Occupancy=o)
            y = mle_model.get_cpds('AC').get_value(AC='On', Weather=w, Occupancy=o)
            z = bayes_model.get_cpds('AC').get_value(AC='On', Weather=w, Occupancy=o)
            print(f'{w:7} {o:7} {x:.4f}  {y:.4f}  {z:.4f}')

    mle = get_queries(mle_model)
    bayes = get_queries(bayes_model)
    print('Query  Expert   MLE      Bayesian  |Diff|MLE  |Diff|Bayes')
    diff_mle = []
    diff_bayes = []
    for i in range(7):
        d1 = abs(expert[i] - mle[i])
        d2 = abs(expert[i] - bayes[i])
        diff_mle.append(d1)
        diff_bayes.append(d2)
        print(f'Q{i + 1}     {expert[i]:.4f}   {mle[i]:.4f}   {bayes[i]:.4f}    {d1:.4f}     {d2:.4f}')
    mle_errors.append(sum(diff_mle) / 7)
    bayes_errors.append(sum(diff_bayes) / 7)
    print('mean abs diff: MLE', round(mle_errors[-1], 4), ' Bayesian', round(bayes_errors[-1], 4))

    if n == 500:
        worst = 0
        for i in range(7):
            if max(diff_mle[i], diff_bayes[i]) > max(diff_mle[worst], diff_bayes[worst]):
                worst = i
        print('largest error for 500 samples: Q' + str(worst + 1))

plt.plot(sizes, mle_errors, marker='o', label='MLE')
plt.plot(sizes, bayes_errors, marker='o', label='Bayesian')
plt.xlabel('dataset size')
plt.ylabel('mean absolute difference')
plt.legend()
plt.savefig('mae_vs_samples.png')

