__attribute__((noinline, visibility("default"))) int bse_probe(int a) {
    return a + 13;
}

int main(void) {
    return bse_probe(2) == 15 ? 0 : 1;
}
