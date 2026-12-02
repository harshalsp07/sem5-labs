// Iterative Newton-Raphson sqrt(2.0) and geometric series using double + while + if/else
double target = 2.0;
double x = target;
double eps = 1e-9;
int iter = 0;
bool done = false;

while (!done && iter < 20) {
    double next_x = 0.5 * (x + target / x);
    double diff = next_x - x;
    if (diff < 0.0) {
        diff = -diff;
    }
    x = next_x;
    iter = iter + 1;
    if (diff < eps) {
        done = true;
    }
}

print("sqrt(2) =", x, "iterations =", iter, "check x*x =", x * x);
