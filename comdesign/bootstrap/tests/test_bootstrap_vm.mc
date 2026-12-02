// Bootstrap Self-Evaluation Demo: Mini stack/register accumulator VM written IN MiniC+
// Simulates evaluating: (12.5 * 4 + 10) / 3.0 using opcode loop inside MiniC+
int pc = 0;
double acc = 0.0;
double reg = 0.0;
int running = 1;

while (running == 1) {
    if (pc == 0) {
        acc = 12.5;
    } else if (pc == 1) {
        reg = 4;
        acc = acc * reg;
    } else if (pc == 2) {
        acc = acc + 10;
    } else if (pc == 3) {
        acc = acc / 3.0;
    } else {
        running = 0;
    }
    pc = pc + 1;
}

print("MiniC+ self-evaluated VM result =", acc);
