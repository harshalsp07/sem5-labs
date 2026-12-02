// Deliberate error & warning test (expects compilation failure)
int a = 3.75;          // narrowing warning
double b = 2.5;
double bad = b % 2;    // semantic error: % on double
missing_var = 10;      // semantic error: undeclared variable
