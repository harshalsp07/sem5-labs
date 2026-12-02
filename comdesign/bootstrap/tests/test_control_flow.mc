# Control flow (if / else / while), bool, modulo, logical short-circuiting, lexical block scoping
int limit = 15;
int i = 1;
int fizzbuzz_hits = 0;
int sum_even = 0;

while (i <= limit) {
    if (i % 3 == 0 && i % 5 == 0) {
        print(i, "-> FizzBuzz");
        fizzbuzz_hits = fizzbuzz_hits + 1;
    } else if (i % 2 == 0) {
        sum_even = sum_even + i;
    } else {
        int local_sq = i * i;
        if (local_sq > 100 && !(i == 13)) {
            print("odd square > 100:", i, local_sq);
        }
    }
    i = i + 1;
}

bool ok = (fizzbuzz_hits == 1) && (sum_even == 56);
print("sum_even =", sum_even, "hits =", fizzbuzz_hits, "ok =", ok);
