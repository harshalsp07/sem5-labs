#include <stdio.h>
#include <string.h>
#include <dirent.h>
#include <pwd.h>
#include <grp.h>
#include <unistd.h>
#include <sys/stat.h>

void mode_to_string(mode_t mode, char *str) {
    if (S_ISDIR(mode)) str[0] = 'd';
    else if (S_ISLNK(mode)) str[0] = 'l';
    else if (S_ISCHR(mode)) str[0] = 'c';
    else if (S_ISBLK(mode)) str[0] = 'b';
    else if (S_ISFIFO(mode)) str[0] = 'p';
    else if (S_ISSOCK(mode)) str[0] = 's';
    else str[0] = '-';

    str[1] = (mode & S_IRUSR) ? 'r' : '-';
    str[2] = (mode & S_IWUSR) ? 'w' : '-';
    str[3] = (mode & S_ISUID) ? ((mode & S_IXUSR) ? 's' : 'S') : ((mode & S_IXUSR) ? 'x' : '-');
    str[4] = (mode & S_IRGRP) ? 'r' : '-';
    str[5] = (mode & S_IWGRP) ? 'w' : '-';
    str[6] = (mode & S_ISGID) ? ((mode & S_IXGRP) ? 's' : 'S') : ((mode & S_IXGRP) ? 'x' : '-');
    str[7] = (mode & S_IROTH) ? 'r' : '-';
    str[8] = (mode & S_IWOTH) ? 'w' : '-';
    str[9] = (mode & S_ISVTX) ? ((mode & S_IXOTH) ? 't' : 'T') : ((mode & S_IXOTH) ? 'x' : '-');
    str[10] = '\0';
}

int main(int argc, char *argv[]) {
    const char *dir = (argc > 1) ? argv[1] : ".";

    DIR *dp = opendir(dir);
    if (!dp) {
        perror(dir);
        return 1;
    }

    struct dirent *e;
    int count = 0;
    long total = 0;

    while ((e = readdir(dp)) != NULL) {
        if (e->d_name[0] == '.')
            continue;

        char path[1024];
        snprintf(path, sizeof(path), "%s/%s", dir, e->d_name);

        struct stat st;
        if (lstat(path, &st) < 0) {
            perror(path);
            continue;
        }

        char perms[11];
        mode_to_string(st.st_mode, perms);

        struct passwd *pw = getpwuid(st.st_uid);
        struct group *gr = getgrgid(st.st_gid);
        char uname[32], gname[32];

        if (pw)
            snprintf(uname, sizeof(uname), "%s", pw->pw_name);
        else
            snprintf(uname, sizeof(uname), "%u", st.st_uid);

        if (gr)
            snprintf(gname, sizeof(gname), "%s", gr->gr_name);
        else
            snprintf(gname, sizeof(gname), "%u", st.st_gid);

        printf("%8lu %s %2lu %-8s %-8s %8ld %s",
               (unsigned long)st.st_ino,
               perms,
               (unsigned long)st.st_nlink,
               uname,
               gname,
               (long)st.st_size,
               e->d_name);

        if (S_ISLNK(st.st_mode)) {
            char target[1024];
            ssize_t len = readlink(path, target, sizeof(target) - 1);
            if (len != -1) {
                target[len] = '\0';
                printf(" -> %s", target);
            }
        }
        printf("\n");

        count++;
        total += (long)st.st_size;
    }

    closedir(dp);
    printf("%d entries, %ld bytes in total\n", count, total);
    return 0;
}
