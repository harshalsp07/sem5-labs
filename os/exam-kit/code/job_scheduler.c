#include <stdio.h>
#include <stdlib.h>
#include <sys/shm.h>
#include <unistd.h>

#include "job_common.h"

int main(void)
{
    key_t key = jobs_key();
    if (key == (key_t)-1) {
        perror("ftok");
        return EXIT_FAILURE;
    }

    int id = shmget(key, sizeof(SharedJobs), 0400); /* look up, do not create */
    if (id < 0) {
        perror("shmget (run job_generator first)");
        return EXIT_FAILURE;
    }

    const SharedJobs *shared = shmat(id, NULL, SHM_RDONLY);
    if (shared == (void *)-1) {
        perror("shmat");
        return EXIT_FAILURE;
    }

    if (shared->job_count < 1 || shared->job_count > MAX_JOBS) {
        fprintf(stderr, "Invalid job count in shared memory\n");
        shmdt(shared);
        return EXIT_FAILURE;
    }

    int done[MAX_JOBS] = {0};
    int remaining = shared->job_count;
    printf("Scheduler: %d job(s), higher priority first\n", remaining);

    while (remaining > 0) {
        int best = -1;
        for (int i = 0; i < shared->job_count; ++i) {
            if (done[i])
                continue;
            /* Strict '>' keeps the earlier job when priorities tie. */
            if (best < 0 ||
                shared->jobs[i].priority > shared->jobs[best].priority)
                best = i;
        }

        if (best < 0) {
            fprintf(stderr, "No runnable job found\n");
            break;
        }

        const Job *j = &shared->jobs[best];
        printf("Running Job %d (priority %d, burst %d)\n",
               j->job_id, j->priority, j->cpu_burst_time);
        fflush(stdout);
        sleep((unsigned int)j->cpu_burst_time);

        done[best] = 1;
        --remaining;
    }

    printf("All jobs completed\n");
    if (shmdt(shared) < 0) {
        perror("shmdt");
        return EXIT_FAILURE;
    }
    if (shmctl(id, IPC_RMID, NULL) < 0) {
        perror("shmctl");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
