#include <limits.h>
#include <stdio.h>
#include <string.h>

#ifdef THREE_PROCESS
#define NPROC 3
#define NRES 4
static int A[NRES] = {2,1,0,0};
static int C[NPROC][NRES] = {{0,0,1,0}, {2,0,0,1}, {0,1,2,0}};
static int R[NPROC][NRES] = {{2,0,0,1}, {1,0,1,0}, {2,1,1,0}};
#else
#define NPROC 7
#define NRES 6

/* Seven-process graph from Lab 10. Resources R,S,T,U,V,W. */
int A[NRES] = {0, 1, 0, 0, 0, 0}; /* only S is free initially */

int C[NPROC][NRES] = {
    {1, 0, 0, 0, 0, 0}, /* A holds R */
    {0, 0, 0, 0, 0, 0}, /* B holds nothing */
    {0, 0, 0, 0, 0, 0}, /* C holds nothing */
    {0, 0, 0, 1, 0, 0}, /* D holds U */
    {0, 0, 1, 0, 0, 0}, /* E holds T */
    {0, 0, 0, 0, 0, 1}, /* F holds W */
    {0, 0, 0, 0, 1, 0}, /* G holds V */
};

int R[NPROC][NRES] = {
    {0, 1, 0, 0, 0, 0}, /* A wants S */
    {0, 0, 1, 0, 0, 0}, /* B wants T */
    {0, 1, 0, 0, 0, 0}, /* C wants S */
    {0, 1, 1, 0, 0, 0}, /* D wants S and T */
    {0, 0, 0, 0, 1, 0}, /* E wants V */
    {0, 1, 0, 0, 0, 0}, /* F wants S */
    {0, 0, 0, 1, 0, 0}, /* G wants U */
};
#endif

static int detect(int finished[NPROC], const int alive[NPROC])
{
    int work[NRES];
    for (int j = 0; j < NRES; ++j)
        work[j] = A[j];
    for (int i = 0; i < NPROC; ++i)
        finished[i] = 0;

    int progress = 1;
    while (progress) {
        progress = 0;
        for (int i = 0; i < NPROC; ++i) {
            if (finished[i] || !alive[i])
                continue;
            int ok = 1;
            for (int j = 0; j < NRES; ++j)
                if (R[i][j] > work[j])
                    ok = 0;
            if (ok) {
                for (int j = 0; j < NRES; ++j)
                    work[j] += C[i][j];
                finished[i] = 1;
                progress = 1;
                printf("P%d finishes, A =", i + 1);
                for (int j = 0; j < NRES; ++j)
                    printf(" %d", work[j]);
                printf("\n");
            }
        }
    }

    int dead = 0;
    for (int i = 0; i < NPROC; ++i)
        if (alive[i] && !finished[i])
            ++dead;
    return dead;
}

int main(int argc, char **argv)
{
    int detect_only = argc == 2 && strcmp(argv[1], "detect") == 0;
    if (argc != 1 && !detect_only) {
        fprintf(stderr, "Usage: %s [detect]\n", argv[0]);
        return 1;
    }
    int alive[NPROC];
    for (int i = 0; i < NPROC; ++i)
        alive[i] = 1;

    for (;;) {
        int finished[NPROC];
        int dead = detect(finished, alive);
        if (dead == 0)
            break;

        printf("DEADLOCK. Deadlocked:");
        for (int i = 0; i < NPROC; ++i)
            if (alive[i] && !finished[i])
                printf(" P%d", i + 1);
        printf("\n");
        if (detect_only) return 0;

        /* Victim: deadlocked process holding the fewest resource instances. */
        int victim = -1, fewest = INT_MAX;
        for (int i = 0; i < NPROC; ++i) {
            if (!alive[i] || finished[i])
                continue;
            int held = 0;
            for (int j = 0; j < NRES; ++j)
                held += C[i][j];
            if (held < fewest) {
                fewest = held;
                victim = i;
            }
        }

        if (victim < 0)
            break;

        printf("Killing P%d (holds %d resource instance%s)\n",
               victim + 1, fewest, fewest == 1 ? "" : "s");
        for (int j = 0; j < NRES; ++j) {
            A[j] += C[victim][j];
            C[victim][j] = 0;
            R[victim][j] = 0;
        }
        alive[victim] = 0;
    }

    printf("No deadlock among the surviving processes.\n");
    return 0;
}
