from std.time import perf_counter_ns


comptime WIDTH = 500
comptime HEIGHT = 500
comptime STEPS = 200
comptime IGNITION_PROBABILITY = 0.62


def next_random(mut state: Int) -> Float64:
    state = (state * 48271) % 2147483647
    return Float64(state) / 2147483647.0


def main():
    var cell_count = WIDTH * HEIGHT
    var current = List[Int]()
    var next = List[Int]()
    for _ in range(cell_count):
        current.append(0)
        next.append(0)

    var random_state = 2026
    current[(HEIGHT // 2) * WIDTH + (WIDTH // 2)] = 1

    var start = perf_counter_ns()

    for _ in range(STEPS):
        for row in range(HEIGHT):
            for col in range(WIDTH):
                var index = row * WIDTH + col
                if current[index] == 1:
                    next[index] = 2
                    continue
                if current[index] == 2:
                    next[index] = 2
                    continue

                var burning_neighbors = 0
                if row > 0 and current[index - WIDTH] == 1:
                    burning_neighbors += 1
                if row + 1 < HEIGHT and current[index + WIDTH] == 1:
                    burning_neighbors += 1
                if col > 0 and current[index - 1] == 1:
                    burning_neighbors += 1
                if col + 1 < WIDTH and current[index + 1] == 1:
                    burning_neighbors += 1

                if burning_neighbors > 0:
                    var survival_probability = 1.0
                    for _ in range(burning_neighbors):
                        survival_probability *= 1.0 - IGNITION_PROBABILITY
                    var ignition_chance = 1.0 - survival_probability
                    if next_random(random_state) < ignition_chance:
                        next[index] = 1
                    else:
                        next[index] = 0
                else:
                    next[index] = 0

        swap(current, next)

    var elapsed_ns = perf_counter_ns() - start
    var simulation_seconds = Float64(elapsed_ns) / 1.0e9

    var burned = 0
    var active = 0
    for index in range(cell_count):
        if current[index] == 2:
            burned += 1
        elif current[index] == 1:
            active += 1

    print("SIMULATION_SECONDS=", simulation_seconds)
    print("GRID=", WIDTH, "x", HEIGHT, " STEPS=", STEPS, " BURNED=", burned, " ACTIVE=", active)
    print("Vista final (cada caracter representa aproximadamente 10x10 celdas):")
    for row in range(0, HEIGHT, 10):
        var line = ""
        for col in range(0, WIDTH, 10):
            var state = current[row * WIDTH + col]
            if state == 1:
                line += "#"
            elif state == 2:
                line += "+"
            else:
                line += "."
        print(line)
