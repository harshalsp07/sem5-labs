#ifndef JOB_COMMON_H
#define JOB_COMMON_H

#include <sys/ipc.h>
#include <sys/shm.h>

#define MAX_JOBS 5

typedef struct {
    int job_id;
    int priority;       /* larger number = higher priority */
    int cpu_burst_time; /* seconds used to simulate execution */
} Job;

typedef struct {
    int job_count;
    Job jobs[MAX_JOBS];
} SharedJobs;

/*
 * The key is derived from a file that must exist in both programs' current
 * directory. The repository contains an empty file named shmfile for this.
 * ftok() does not create the file.
 */
static inline key_t jobs_key(void)
{
    return ftok("shmfile", 65);
}

#endif
