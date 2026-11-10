#include <stdio.h>
#include <limits.h>

#define NPROC 7
#define NRES 6

/* Slides 21-24. Resources: tape drives, plotters, scanners, CD-ROMs */
int A[NRES] = { 0, 1, 0, 0, 0, 0 };  /* Available */

int C[NPROC][NRES] = {         /* Current allocation: who has what */
    { 1, 0, 0, 0, 0, 0 },            /* A */
    { 0, 0, 0, 0, 0, 0 },            /* B */
    { 0, 0, 0, 0, 0, 0 },            /* C */
    { 0, 0, 0, 1, 0, 0 },            /* D */
    { 0, 0, 1, 0, 0, 0 },            /* E */
    { 0, 0, 0, 0, 0, 1 },            /* F */
    { 0, 0, 0, 0, 1, 0 },            /* G */
};

int R[NPROC][NRES] = {         /* Requests: who is waiting for what */
    { 0, 1, 0, 0, 0, 0 },            /* A */
    { 0, 0, 1, 0, 0, 0 },            /* B */
    { 0, 1, 0, 0, 0, 0 },            /* C */
    { 0, 1, 1, 0, 0, 0 },            /* D */
    { 0, 0, 0, 0, 1, 0 },            /* E */
    { 0, 1, 0, 0, 0, 0 },            /* F */
    { 0, 0, 0, 1, 0, 0 },            /* G */
};

/* Returns the number of deadlocked processes; finished[i] = 1 if Pi can finish */
int detect(int finished[NPROC]) {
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
            int ok = 1;  /* Can the request of Pi be met? */
            for (int j = 0; j < NRES; ++j)
                if (R[i][j] > work[j])
                    ok = 0;
            if (ok) {    /* Pi runs to completion and returns everything */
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

    int deadlocked = 0;
    for (int i = 0; i < NPROC; ++i)
        if (!finished[i])
            deadlocked++;
    return deadlocked;
}

int main(void) {
    int finished[NPROC];

    while (detect(finished) > 0){
        printf("DEADLOCK, deadlocked processes:");
        for (int i = 0; i < NPROC; ++i)
            if (!finished[i])
                printf(" P%d", i + 1);
        printf("\n");
        printf("Recovery:\n");
        int target = -1;
	int min_resources = INT_MAX;
        for (int i = 0; i < NPROC; ++i){
            if (!finished[i]){
		    int resources_count = 0;
		    for (int j = 0; j < NRES; ++j){
			resources_count += C[i][j];
		    }
		    if (resources_count < min_resources){
			    target = i;
			    min_resources = resources_count;
		    }
            }
        }
	for (int i = 0; i < NRES; ++i){
		A[i] += C[target][i];
		C[target][i] = 0;
		R[target][i] = 0;
	}
	printf("Killed: P%d\n",target + 1);
    }
    printf("\nNo deadlock !!");
    return 0;
}
