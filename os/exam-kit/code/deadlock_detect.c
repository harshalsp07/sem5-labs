#include <stdio.h>
#include <string.h>

#define NPROC 3
#define NRES 4

/* Resources: tape drives, plotters, scanners, CD-ROMs. */
int A[NRES] = {2, 1, 0, 0}; /* Available */

int C[NPROC][NRES] = {
    {0, 0, 1, 0}, /* P1 holds a scanner */
    {2, 0, 0, 1}, /* P2 holds tapes and a CD-ROM */
    {0, 1, 2, 0}, /* P3 holds a plotter and scanners */
};

/* Handout original: P3 does not ask for a scanner yet. */
int R[NPROC][NRES] = {
    {2, 0, 0, 1},
    {1, 0, 1, 0},
    {2, 1, 0, 0},
};

static int leq(const int request[NRES], const int work[NRES])
{
    for (int j = 0; j < NRES; ++j)
        if (request[j] > work[j])
            return 0;
    return 1;
}

static int detect(int finished[NPROC])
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
            if (finished[i])
                continue;
            if (leq(R[i], work)) {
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

    int count = 0;
    for (int i = 0; i < NPROC; ++i)
        if (!finished[i])
            ++count;
    return count;
}

int main(int argc, char *argv[])
{
    if (argc > 1 && strcmp(argv[1], "scanner") == 0)
        R[2][2] = 1; /* P3 now also wants a scanner */

    int finished[NPROC];
    int dead = detect(finished);

    printf("Deadlocked processes:");
    if (dead == 0)
        printf(" none\n");
    else {
        for (int i = 0; i < NPROC; ++i)
            if (!finished[i])
                printf(" P%d", i + 1);
        printf("\n");
    }
    return 0;
}
