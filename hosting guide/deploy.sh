#/bin/bash
sudo cp "hosting guide/default" /etc/nginx/sites-available/default
sudo cp "hosting guide/cipher_esport.service" /etc/systemd/system/cipher_esport.service

sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable cipher_esport
sudo systemctl restart cipher_esport
sudo systemctl reload nginx