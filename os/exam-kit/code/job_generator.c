#include <stdio.h>
#include <stdlib.h>
#include <sys/shm.h>

#include "job_common.h"

int main(void)
{
    int count;
    printf("Enter number of jobs (1-%d): ", MAX_JOBS);
    if (scanf("%d", &count) != 1 || count < 1 || count > MAX_JOBS) {
        fprintf(stderr, "Invalid job count\n");
        return EXIT_FAILURE;
    }

    Job input[MAX_JOBS];
    printf("Enter: job_id priority cpu_burst_time\n");
    for (int i = 0; i < count; ++i) {
        if (scanf("%d %d %d", &input[i].job_id, &input[i].priority,
                  &input[i].cpu_burst_time) != 3 ||
            input[i].cpu_burst_time < 1) {
            fprintf(stderr, "Invalid job\n");
            return EXIT_FAILURE;
        }
    }

    key_t key = jobs_key();
    if (key == (key_t)-1) {
        perror("ftok");
        return EXIT_FAILURE;
    }

    int id = shmget(key, sizeof(SharedJobs), 0600 | IPC_CREAT | IPC_EXCL);
    if (id < 0) {
        perror("shmget");
        return EXIT_FAILURE;
    }

    SharedJobs *shared = shmat(id, NULL, 0);
    if (shared == (void *)-1) {
        perror("shmat");
        shmctl(id, IPC_RMID, NULL);
        return EXIT_FAILURE;
    }

    /*
     * Run the generator to completion before starting the scheduler.
     * For concurrent startup, add an explicit publication protocol.
     */
    shared->job_count = 0;
    for (int i = 0; i < count; ++i)
        shared->jobs[i] = input[i];
    shared->job_count = count;

    printf("Generated %d job(s) in segment %d\n", count, id);

    if (shmdt(shared) < 0) {
        perror("shmdt");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
