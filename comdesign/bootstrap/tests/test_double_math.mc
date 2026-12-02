// Double-precision arithmetic, mixed int/double promotion, unary ops, and constant folding
int count = 4;
double pi = 3.14159265;
double radius = 2.5;
double area = pi * radius * radius;
double avg = (10 + 20 + 30 + 40) / (count * 1.0);
double folded = (24 - 5) * 3 + 0.5;
double neg = -radius * 2 + 7.5;

print("pi =", pi);
print("area =", area);
print("avg =", avg);
print("folded =", folded);
print("neg =", neg);
