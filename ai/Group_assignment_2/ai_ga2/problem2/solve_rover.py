import heapq
import time

routes_std = {
    'Base': ['SiteA', 'SiteB'], 'SiteA': ['Base', 'SiteC'], 'SiteB': ['Base', 'SiteD'],
    'SiteC': ['SiteA', 'SiteE', 'SiteD'], 'SiteD': ['SiteB', 'SiteE'],
    'SiteE': ['SiteC', 'SiteD', 'SiteF'], 'SiteF': ['SiteE']
}
# dust storm: Base <-> SiteB closed
routes_ext = {
    'Base': ['SiteA'], 'SiteA': ['Base', 'SiteC'], 'SiteB': ['SiteD'],
    'SiteC': ['SiteA', 'SiteE', 'SiteD'], 'SiteD': ['SiteB', 'SiteE'],
    'SiteE': ['SiteC', 'SiteD', 'SiteF'], 'SiteF': ['SiteE']
}

# rocks are numbered 0.. (Rock1 is index 0), start location of each rock
rocks_std = ['SiteA', 'SiteB', 'SiteC', 'SiteD', 'SiteF']
rocks_ext = ['SiteA', 'SiteB', 'SiteC', 'SiteD', 'SiteF', 'SiteE', 'SiteF']
hard_std = [2, 4]
hard_ext = [2, 4, 6]

# state = (rover location, has drill, tuple of rock locations)
# a rock location is a site, 'Bay1', 'Bay2' or 'Base' (delivered)


def get_next_states(state, routes, hard):
    rover, drill, rocks = state
    result = []

    for site in routes[rover]:
        result.append(('move ' + rover + ' ' + site, (site, drill, rocks)))

    if rover == 'SiteE' and not drill:
        result.append(('pick-drill', (rover, True, rocks)))

    for i in range(len(rocks)):
        if rocks[i] == rover and (i not in hard or drill):
            for bay in ['Bay1', 'Bay2']:
                if bay not in rocks:
                    new_rocks = list(rocks)
                    new_rocks[i] = bay
                    result.append(('collect Rock' + str(i + 1) + ' ' + bay + ' ' + rover,
                                   (rover, drill, tuple(new_rocks))))
                    break

    # rocks are only deposited at Base
    if rover == 'Base':
        for i in range(len(rocks)):
            if rocks[i] in ['Bay1', 'Bay2']:
                new_rocks = list(rocks)
                new_rocks[i] = 'Base'
                result.append(('deposit Rock' + str(i + 1) + ' ' + rocks[i] + ' Base',
                               (rover, drill, tuple(new_rocks))))
    return result


def heuristic(state):
    # a rock still on a site needs collect + deposit, a rock in a bay needs deposit
    total = 0
    for loc in state[2]:
        if loc == 'Base':
            total += 0
        elif loc == 'Bay1' or loc == 'Bay2':
            total += 1
        else:
            total += 2
    return total


def search(routes, rock_list, hard, greedy):
    start = ('Base', False, tuple(rock_list))
    queue = [(heuristic(start), 0, 0, start, [])]
    best_cost = {start: 0}
    counter = 0
    expanded = 0
    while queue:
        f, cost, _, state, plan = heapq.heappop(queue)
        expanded += 1
        if state[0] == 'Base' and all(r == 'Base' for r in state[2]):
            return plan, expanded
        for action, new_state in get_next_states(state, routes, hard):
            new_cost = cost + 1
            if new_state in best_cost and (greedy or best_cost[new_state] <= new_cost):
                continue
            best_cost[new_state] = new_cost
            counter += 1
            if greedy:
                priority = heuristic(new_state)
            else:
                priority = new_cost + heuristic(new_state)
            heapq.heappush(queue, (priority, new_cost, counter, new_state, plan + [action]))


def verify(plan, routes, rock_list, hard):
    rover = 'Base'
    drill = False
    rocks = list(rock_list)
    for step in plan:
        words = step.split()
        if words[0] == 'move':
            assert rover == words[1] and words[2] in routes[rover]
            rover = words[2]
        elif words[0] == 'pick-drill':
            assert rover == 'SiteE'
            drill = True
        elif words[0] == 'collect':
            i = int(words[1][4:]) - 1
            assert rocks[i] == rover and words[2] not in rocks
            assert i not in hard or drill
            rocks[i] = words[2]
        elif words[0] == 'deposit':
            i = int(words[1][4:]) - 1
            assert rocks[i] == words[2] and rover == 'Base'
            rocks[i] = rover
    print('final state: rover at', rover, ', rocks', rocks, ', bays empty:',
          'Bay1' not in rocks and 'Bay2' not in rocks)
    print('goal reached:', rover == 'Base' and all(r == 'Base' for r in rocks))


scenarios = [('Standard', routes_std, rocks_std, hard_std),
             ('Extended', routes_ext, rocks_ext, hard_ext)]
for name, routes, rock_list, hard in scenarios:
    for config, greedy in [('Satisficing (greedy best-first)', True), ('Optimal (A*)', False)]:
        start_time = time.time()
        plan, expanded = search(routes, rock_list, hard, greedy)
        taken = time.time() - start_time
        print(name, '-', config)
        print('plan length:', len(plan), ' states expanded:', expanded, ' time:', round(taken, 3), 's')
        for i in range(len(plan)):
            print(i + 1, plan[i])
        verify(plan, routes, rock_list, hard)
        print()
