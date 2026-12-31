/* Distance fields for nav.py: the same search as nav.py_bfs, level by level.
 * Built by native.py. Keep the two in step (tests/test_native.py compares them). */
#include <stdint.h>

/* walk, op: w * h bytes, 1 where walkable / open. src, start: n source cells and their
 * levels, sorted by level. dist: w * h, all -1. queue: room for w * h cells. */
void antfarm_bfs(const uint8_t *walk, const uint8_t *op, int32_t w, int32_t h,
                 const int32_t *src, const int32_t *start, int32_t n, int32_t max_dist,
                 int16_t *dist, int32_t *queue)
{
    static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
    static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    int32_t head = 0, tail = 0, next = 0, d = 0;

    for (;;) {
        while (next < n && start[next] <= d) {
            int32_t i = src[next++];
            if (dist[i] < 0) {
                dist[i] = (int16_t)d;
                queue[tail++] = i;
            }
        }
        if (d >= max_dist || (head == tail && next >= n))
            return;
        for (int32_t end = tail; head < end; head++) {
            int32_t i = queue[head], y = i / w, x = i - y * w;
            for (int k = 0; k < 8; k++) {
                int32_t nx = x + DX[k], ny = y + DY[k], j;
                if (nx < 0 || ny < 0 || nx >= w || ny >= h)
                    continue;
                j = ny * w + nx;
                if (dist[j] >= 0 || !walk[j])
                    continue;
                /* a diagonal needs one open side cell */
                if (DX[k] && DY[k] && !(op[y * w + nx] || op[ny * w + x]))
                    continue;
                dist[j] = (int16_t)(d + 1);
                queue[tail++] = j;
            }
        }
        d++;
    }
}
