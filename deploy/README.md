# Serverga deploy (Ubuntu)

Bitta skript o'rnatadi va keyin yangilaydi: PostgreSQL, nginx, gunicorn (systemd),
kod `/opt/alstar-backend`, yuklangan fayllar `/srv/alstar/media`.

## Birinchi o'rnatish

```bash
git clone https://github.com/xojimuhammedov/alstar-backend.git /tmp/alstar-backend
sudo bash /tmp/alstar-backend/deploy/setup.sh
```

Skript `/opt/alstar-backend/.env` ni o'zi yaratadi (maxfiy kalit, baza paroli, admin
paroli — tasodifiy, ekranga chiqarilmaydi). Admin paroli:

```bash
sudo grep ADMIN_PASSWORD /opt/alstar-backend/.env
```

Kirgandan keyin adminkada parolni almashtiring.

## Yangilash

GitHub'ga push qilingandan keyin serverda:

```bash
sudo bash /opt/alstar-backend/deploy/setup.sh
```

`seed_alstar` faqat yetishmaganini qo'shadi; adminkadagi tahrirlar saqlanadi.

## Domen va HTTPS (bajarilgan, 2026-12-14)

- DNS: Plesk (watermelon.sarkor.uz) → `alstar.uz` zonasi → `api` `A` 161.35.65.148.
  Pochta yozuvlari (MX, mail, SPF, DKIM, DMARC) alohida, ularga tegilmagan.
- Sertifikat: `sudo certbot --nginx -d api.alstar.uz --redirect`. `certbot.timer` uni o'zi
  yangilaydi. HTTP va IP manzilga kelgan so'rovlar `https://api.alstar.uz` ga yo'naltiriladi.
- `.env`: `SESSION_COOKIE_SECURE=true`, `CSRF_COOKIE_SECURE=true`,
  `DJANGO_CSRF_TRUSTED_ORIGINS=https://api.alstar.uz`.
- `setup.sh` mavjud nginx faylini qayta yozmaydi, shuning uchun HTTPS sozlamasi saqlanadi.
- alstar-web build'ida `VITE_API_URL=https://api.alstar.uz`.

## Foydali buyruqlar

```bash
sudo systemctl status alstar-backend         # holat
sudo journalctl -u alstar-backend -f          # loglar
sudo -u alstar -H bash -lc 'cd /opt/alstar-backend && ~/.local/bin/uv run python manage.py changepassword admin'
```
