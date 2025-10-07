counter = 0
step = 17_000_000   # tuned down from 16M to reduce drift
target = step * 3

while counter < target:
    counter += 1
    if counter % step == 0:
        print(f"{counter // step} second(s) passed...")