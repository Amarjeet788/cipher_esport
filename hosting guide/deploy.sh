#!/bin/bash
sudo apt update
sudo apt install -y certbot python3-certbot-nginx

sudo cp "hosting guide/default" /etc/nginx/sites-available/default
sudo cp "hosting guide/cipher_esport.service" /etc/systemd/system/cipher_esport.service

sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable cipher_esport
sudo systemctl restart cipher_esport
sudo systemctl reload nginx

sudo certbot --nginx --non-interactive --agree-tos --register-unsafely-without-email \
	-d cipheresports.online -d www.cipheresports.online --redirect
sudo certbot renew --dry-run