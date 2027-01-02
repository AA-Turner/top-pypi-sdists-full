# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Uyarıdaki neden cümlesi (`Kekik.http.outage_text`)."""

from Kekik.http import DNSError, HTTPError, Timeout, outage_text
from types      import SimpleNamespace
import builtins, unittest


class NedenCumlesi(unittest.TestCase):
    def test_bilinen_neden_yazilir_bilinmeyen_gunluge_yonlenir(self):
        def http(kod):
            return HTTPError("", 0, SimpleNamespace(status_code=kod))

        for hata, metin in (
            (Timeout("curl: (28)"), "Kaynak zamanında yanıt vermedi."),
            (TimeoutError(), "Kaynak zamanında yanıt vermedi."),
            (http(503), "Kaynak şu an yanıt vermiyor (503)."),
            (http(429), "Kaynak şu an yanıt vermiyor (429)."),
            (DNSError("curl: (6)"), "Kaynağa bağlanılamadı."),
            (builtins.ConnectionResetError(), "Kaynağa bağlanılamadı."),
            (http(404), "Nedeni günlükte."),
            (KeyError("x"), "Nedeni günlükte."),
        ):
            with self.subTest(repr(hata)):
                self.assertEqual(outage_text(hata), metin)


if __name__ == "__main__":
    unittest.main()
