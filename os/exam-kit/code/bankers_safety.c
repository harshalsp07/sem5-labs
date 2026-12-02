#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NPROC 3
#define NRES 1

int Max[NPROC][NRES] = {{9}, {4}, {7}};
int Alloc[NPROC][NRES] = {{3}, {2}, {2}};
int Avail[NRES] = {3};

static int is_safe(int order[NPROC])
{
    int work[NRES];
    int done[NPROC] = {0};
    for (int j = 0; j < NRES; ++j)
        work[j] = Avail[j];

    int count = 0;
    int progress = 1;
    while (progress) {
        progress = 0;
        for (int i = 0; i < NPROC; ++i) {
            if (done[i])
                continue;
            int fits = 1;
            for (int j = 0; j < NRES; ++j)
                if (Max[i][j] - Alloc[i][j] > work[j])
                    fits = 0;
            if (fits) {
                for (int j = 0; j < NRES; ++j)
                    work[j] += Alloc[i][j];
                done[i] = 1;
                order[count++] = i;
                progress = 1;
            }
        }
    }
    return count == NPROC;
}

static void print_order(const char *label, const int order[NPROC], int ok)
{
    printf("%s:", label);
    if (!ok) {
        printf(" UNSAFE, finished");
        for (int i = 0; i < NPROC; ++i)
            if (order[i] >= 0)
                printf(" %c", 'A' + order[i]);
        printf("\n");
        return;
    }
    for (int i = 0; i < NPROC; ++i)
        printf(" %c", 'A' + order[i]);
    printf(" -> SAFE\n");
}

int main(int argc, char *argv[])
{
    int who = 1;      /* B by default, matching the Lab 10 handout */
    int amount = 2;
    if (argc == 2 && strcmp(argv[1], "unsafe") == 0) {
        Alloc[0][0] = 4;
        Avail[0] = 2;
    } else if (argc == 3) {
        who = atoi(argv[1]);
        amount = atoi(argv[2]);
    } else if (argc != 1) {
        fprintf(stderr, "Usage: %s [unsafe | process amount]\n", argv[0]);
        return EXIT_FAILURE;
    }

    int order[NPROC] = {-1, -1, -1};
    int ok = is_safe(order);
    print_order("Current state", order, ok);

    if (who < 0 || who >= NPROC || amount < 0) {
        fprintf(stderr, "Invalid request\n");
        return EXIT_FAILURE;
    }

    int need = Max[who][0] - Alloc[who][0];
    if (amount > need) {
        printf("%c requests %d: ERROR, more than Need=%d\n",
               'A' + who, amount, need);
        return 0;
    }
    if (amount > Avail[0]) {
        printf("%c requests %d: WAIT, only %d available\n",
               'A' + who, amount, Avail[0]);
        return 0;
    }

    Avail[0] -= amount;
    Alloc[who][0] += amount;

    for (int i = 0; i < NPROC; ++i)
        order[i] = -1;
    ok = is_safe(order);
    print_order("After tentative grant", order, ok);

    if (ok) {
        printf("%c's request for %d: GRANTED\n", 'A' + who, amount);
    } else {
        Avail[0] += amount;
        Alloc[who][0] -= amount;
        printf("%c's request for %d: POSTPONED (rolled back)\n",
               'A' + who, amount);
    }
    printf("Available = %d\n", Avail[0]);
    return 0;
}
