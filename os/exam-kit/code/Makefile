CC ?= gcc
CFLAGS ?= -std=gnu11 -Wall -Wextra -O2 -g

BINS = head5 mycp mygrep fileinfo cat_mini touch_mini wc_mini pwd_mini \
       mkdir_mini rmdir_mini rm_mini student_file \
       pipe_arith bounded_buffer posix_ring job_generator job_scheduler \
       tcp_unit_server tcp_unit_client signal_control \
       file_server file_client capture_child fd_offsets signal_task4 \
       race_condition race_no_delay version_a version_b version_c \
       peterson peterson_no_wait \
       bakery mutex_counter dining_sem deadlock_detect deadlock_recovery \
       bankers_safety bankers_multi \
       bankers_request philosophers_flock deadlock_recovery3 \
       myls mymv links_demo recursive_count

all: $(BINS)

# Generic C program rule.
%: %.c
	$(CC) $(CFLAGS) $< -o $@

# Programs whose headers must trigger a rebuild.
head5 mycp mygrep fileinfo cat_mini wc_mini student_file links_demo pipe_arith capture_child: %: %.c io_helpers.h
	$(CC) $(CFLAGS) $< -o $@

file_server file_client: %: %.c net_helpers.h io_helpers.h
	$(CC) $(CFLAGS) $< -o $@

tcp_unit_server tcp_unit_client: %: %.c net_helpers.h
	$(CC) $(CFLAGS) $< -o $@

job_generator job_scheduler: %: %.c job_common.h
	$(CC) $(CFLAGS) $< -o $@

# Process-shared mutex/semaphore programs need the pthread library.
bounded_buffer posix_ring mutex_counter dining_sem: %: %.c
	$(CC) $(CFLAGS) -pthread $< -o $@

deadlock_recovery3: deadlock_recovery.c
	$(CC) $(CFLAGS) -DTHREE_PROCESS $< -o $@

signal_task4: signal_control.c
	$(CC) $(CFLAGS) -DUSE_SIGNAL $< -o $@

clean:
	rm -f $(BINS)

test: all
	python3 smoke_test.py

.PHONY: all clean test
