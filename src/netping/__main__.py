from .cli import parse_args


def main() -> int:
    config = parse_args()
    targets = list(config.hosts)
    if config.gateway:
        targets.insert(0, config.gateway_ip or "gateway otomatis")
    print("Konfigurasi valid. Target:", ", ".join(targets))
    print("Tahap 2 hanya memvalidasi konfigurasi. Monitoring belum tersedia.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
