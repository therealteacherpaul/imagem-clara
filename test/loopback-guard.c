/* Linux smoke test helper: block non-loopback IP sockets at libc boundary. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>
#include <string.h>

static int denied(const struct sockaddr *addr) {
    if (!addr) return 0;  /* Connected sockets were checked at connect(). */
    if (addr->sa_family == AF_INET) {
        const struct sockaddr_in *ip = (const struct sockaddr_in *)addr;
        return (ntohl(ip->sin_addr.s_addr) >> 24) != 127;
    }
    if (addr->sa_family == AF_INET6) {
        const struct in6_addr *ip = &((const struct sockaddr_in6 *)addr)->sin6_addr;
        return !IN6_IS_ADDR_LOOPBACK(ip) && !(IN6_IS_ADDR_V4MAPPED(ip) && ip->s6_addr[12] == 127);
    }
    return 0;
}
static int block_attempt(void) {
    const char *path = getenv("CLARA_NET_GUARD_LOG");
    if (path && *path) {
        int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0600);
        if (fd >= 0) {
            static const char line[] = ": non-loopback attempt blocked\n";
            const char *program = program_invocation_short_name ? program_invocation_short_name : "unknown";
            (void)write(fd, program, strnlen(program, 64));
            (void)write(fd, line, sizeof(line)-1);
            close(fd);
        }
    }
    errno = ENETUNREACH;
    return -1;
}
int connect(int fd, const struct sockaddr *addr, socklen_t size) {
    if (denied(addr)) return block_attempt();
    int (*next)(int, const struct sockaddr *, socklen_t) = dlsym(RTLD_NEXT, "connect");
    return next(fd, addr, size);
}
ssize_t sendto(int fd, const void *buf, size_t n, int flags, const struct sockaddr *addr, socklen_t size) {
    if (denied(addr)) return block_attempt();
    ssize_t (*next)(int, const void *, size_t, int, const struct sockaddr *, socklen_t) = dlsym(RTLD_NEXT, "sendto");
    return next(fd, buf, n, flags, addr, size);
}
ssize_t sendmsg(int fd, const struct msghdr *msg, int flags) {
    if (msg && denied(msg->msg_name)) return block_attempt();
    ssize_t (*next)(int, const struct msghdr *, int) = dlsym(RTLD_NEXT, "sendmsg");
    return next(fd, msg, flags);
}
int sendmmsg(int fd, struct mmsghdr *messages, unsigned int count, int flags) {
    for (unsigned int i = 0; i < count; i++) if (denied(messages[i].msg_hdr.msg_name)) return block_attempt();
    int (*next)(int, struct mmsghdr *, unsigned int, int) = dlsym(RTLD_NEXT, "sendmmsg");
    return next(fd, messages, count, flags);
}
