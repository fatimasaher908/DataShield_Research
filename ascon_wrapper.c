#include <stddef.h>
#include <stdint.h>
#include <limits.h>

#define CRYPTO_KEYBYTES 16
#define CRYPTO_NPUBBYTES 16
#define CRYPTO_ABYTES 16

int crypto_aead_encrypt(
    unsigned char *c,
    unsigned long long *clen,
    const unsigned char *m,
    unsigned long long mlen,
    const unsigned char *ad,
    unsigned long long adlen,
    const unsigned char *nsec,
    const unsigned char *npub,
    const unsigned char *k
);

int crypto_aead_decrypt(
    unsigned char *m,
    unsigned long long *mlen,
    unsigned char *nsec,
    const unsigned char *c,
    unsigned long long clen,
    const unsigned char *ad,
    unsigned long long adlen,
    const unsigned char *npub,
    const unsigned char *k
);

__declspec(dllexport)
int ascon_encrypt(
    unsigned char *output,
    unsigned long long *output_length,
    const unsigned char *input,
    unsigned long long input_length,
    const unsigned char *nonce,
    const unsigned char *key
) {
    return crypto_aead_encrypt(
        output, output_length,
        input, input_length,
        NULL, 0,
        NULL, nonce, key
    );
}

__declspec(dllexport)
int ascon_decrypt(
    unsigned char *output,
    unsigned long long *output_length,
    const unsigned char *input,
    unsigned long long input_length,
    const unsigned char *nonce,
    const unsigned char *key
) {
    return crypto_aead_decrypt(
        output, output_length,
        NULL,
        input, input_length,
        NULL, 0,
        nonce, key
    );
}

