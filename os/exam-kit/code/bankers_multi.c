#include <stdio.h>
#include <string.h>

#define NPROC 5
#define NRES 4

/* T = tape, P = plotter, S = scanner, C = CD-ROM. */
int Max[NPROC][NRES] = {
    {4, 1, 1, 1}, /* A */
    {0, 2, 1, 2}, /* B */
    {4, 2, 1, 0}, /* C */
    {1, 1, 1, 1}, /* D */
    {2, 1, 1, 0}, /* E */
};

int Alloc[NPROC][NRES] = {
    {3, 0, 1, 1},
    {0, 1, 0, 0},
    {1, 1, 1, 0},
    {1, 1, 0, 1},
    {0, 0, 0, 0},
};

int Avail[NRES] = {1, 0, 2, 0};
int Need[NPROC][NRES];

static int is_safe(int seq[NPROC])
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
                if (Need[i][j] > work[j])
                    fits = 0;
            if (fits) {
                for (int j = 0; j < NRES; ++j)
                    work[j] += Alloc[i][j];
                done[i] = 1;
                seq[count++] = i;
                progress = 1;
            }
        }
    }
    return count == NPROC;
}

static int request(int p, const int req[NRES])
{
    for (int j = 0; j < NRES; ++j)
        if (req[j] > Need[p][j]) {
            printf("%c asks: ERROR (exceeds maximum claim)\n", 'A' + p);
            return 0;
        }

    for (int j = 0; j < NRES; ++j)
        if (req[j] > Avail[j]) {
            printf("%c asks: WAIT (not enough free resources)\n", 'A' + p);
            return 0;
        }

    for (int j = 0; j < NRES; ++j) {
        Avail[j] -= req[j];
        Alloc[p][j] += req[j];
        Need[p][j] -= req[j];
    }

    int seq[NPROC];
    if (is_safe(seq)) {
        printf("%c asks: GRANTED, safe sequence", 'A' + p);
        for (int i = 0; i < NPROC; ++i)
            printf(" %c", 'A' + seq[i]);
        printf("\n");
        return 1;
    }

    for (int j = 0; j < NRES; ++j) {
        Avail[j] += req[j];
        Alloc[p][j] -= req[j];
        Need[p][j] += req[j];
    }
    printf("%c asks: DENIED (unsafe after trial), rolled back\n", 'A' + p);
    return 0;
}

static void print_available(void)
{
    printf("Available: %d %d %d %d\n",
           Avail[0], Avail[1], Avail[2], Avail[3]);
}

int main(void)
{
    for (int i = 0; i < NPROC; ++i)
        for (int j = 0; j < NRES; ++j)
            Need[i][j] = Max[i][j] - Alloc[i][j];

    int seq[NPROC];
    for (int i = 0; i < NPROC; ++i) seq[i] = -1;
    int ok = is_safe(seq);
    printf("Initial state: %s, order", ok ? "SAFE" : "UNSAFE");
    for (int i = 0; i < NPROC && seq[i] >= 0; ++i)
        printf(" %c", 'A' + seq[i]);
    printf("\n");

    int b_req[NRES] = {0, 0, 1, 0};
    printf("B requests (0,0,1,0)\n");
    request(1, b_req);
    print_available();

    int e_req[NRES] = {0, 0, 1, 0};
    printf("E requests (0,0,1,0)\n");
    request(4, e_req);
    print_available();
    return 0;
}
