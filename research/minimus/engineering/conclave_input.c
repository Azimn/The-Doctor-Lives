/* Build as a single translation unit to use the donor's exact Draft layout. */
#include "../m3/conclave.c"

int main(void)
{
    static const unsigned char hidden[] = "plain\0moon";
    static const unsigned char visible[] = "plain moon";
    Draft d, saved;
    int m, rejected = 0;
    for (m = 0; m < 5; ++m) {
        int rc;
        if (m3_conclave(m, 2, "event1", "room1", visible, sizeof visible - 1, &d) != 1)
            return 2;
        saved = d;
        rc = m3_conclave(m, 2, "event1", "room1", hidden, sizeof hidden - 1, &d);
        printf("%s visible=%s hidden_rc=%d\n", methods[m], saved.key, rc);
        if (rc == -1 && !strcmp(saved.id, d.id) && !strcmp(saved.key, d.key))
            ++rejected;
        if (m3_conclave(m, 2, "event1", "room1", hidden, 5, &d) !=
            ((m == 0 || m == 3) ? 0 : 1))
            return 3;
    }
    return rejected == 5 ? 0 : 1;
}
