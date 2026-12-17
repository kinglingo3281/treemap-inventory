"""Illustration only. Change variables to actual pilot measurements and loaded costs."""
traditional_min = 6
loaded_hourly_cost = 40
trees_per_day = 100
setup_and_export_min = 35
walk_min_per_tree = 0.80
review_min_per_tree = 1.4
revisit_min_per_flag = 4
equipment = 640
lifetime_accepted_trees = 5000
compute_storage_per_tree = .08
baseline = traditional_min*loaded_hourly_cost/60
for fraction in [.10,.25,.50,.75]:
    minutes=setup_and_export_min/trees_per_day+walk_min_per_tree+review_min_per_tree+fraction*revisit_min_per_flag
    cost=minutes*loaded_hourly_cost/60+equipment/lifetime_accepted_trees+compute_storage_per_tree
    print(f'Revisit {fraction:.0%}, {minutes:.2f} person-min per accepted tree, cost USD {cost:.2f}, '
          f'saving USD {baseline-cost:.2f}, {1-cost/baseline:.1%}')
