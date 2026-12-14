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

## Domen va HTTPS

1. DNS: `api.alstar.uz` uchun `A` yozuv → server IP manzili.
2. Sertifikat:

   ```bash
   sudo apt-get install -y certbot python3-certbot-nginx
   sudo certbot --nginx -d api.alstar.uz --redirect -m info@alstar.uz --agree-tos -n
   ```

3. `/opt/alstar-backend/.env` da cookie'larni xavfsiz qiling va qayta ishga tushiring:

   ```bash
   sudo sed -i 's/^SESSION_COOKIE_SECURE=.*/SESSION_COOKIE_SECURE=true/; s/^CSRF_COOKIE_SECURE=.*/CSRF_COOKIE_SECURE=true/' /opt/alstar-backend/.env
   sudo systemctl restart alstar-backend
   ```

4. alstar-web build'ida `VITE_API_URL=https://api.alstar.uz`.

## Foydali buyruqlar

```bash
sudo systemctl status alstar-backend         # holat
sudo journalctl -u alstar-backend -f          # loglar
sudo -u alstar -H bash -lc 'cd /opt/alstar-backend && ~/.local/bin/uv run python manage.py changepassword admin'
```
