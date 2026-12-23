//! Physical widths shared by the file reader, hashing and Elias–Fano.

macro_rules! widths {
    ($($variant:ident = $bits:literal),+ $(,)?) => {
        /// Number of bits in an ID-list key, including losslessly encoded keys.
        #[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
        #[non_exhaustive]
        #[repr(u8)]
        pub enum IdListFingerprintWidth {
            $($variant = $bits),+
        }

        impl IdListFingerprintWidth {
            /// Supported widths in increasing order.
            pub const ALL: &'static [Self] = &[$(Self::$variant),+];

            /// Encoding token when this width truncates a SHA-256 digest.
            pub const fn digest_token(self) -> &'static str {
                match self {
                    $(Self::$variant => concat!("sha256-", stringify!($bits))),+
                }
            }
        }
    }
}

widths! {
    Bits48 = 48,
    Bits64 = 64,
    Bits128 = 128,
    Bits144 = 144,
}

impl IdListFingerprintWidth {
    /// Number of bytes in a decoded key.
    pub const fn bytes(self) -> usize {
        self as usize / 8
    }
}
