#!/usr/bin/env python3

import os
import subprocess
import ipaddress
import re
import sys

NGINX_AVAILABLE = "/etc/nginx/sites-available"
NGINX_ENABLED = "/etc/nginx/sites-enabled"


def run(cmd):
    print(f"\n>> {cmd}")
    subprocess.run(cmd, shell=True, check=True)


def install_nginx():
    print("\nВстановлення NGINX...")
    run("apt update")
    run("apt install nginx -y")
    run("systemctl enable nginx")
    run("systemctl start nginx")


def is_ip(value):
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def is_domain(domain):
    regex = r"^(?!\-)(?:[a-zA-Z\d\-]{1,63}\.)+[a-zA-Z]{2,}$"
    return re.match(regex, domain)


def create_directory(path):
    os.makedirs(path, exist_ok=True)
    run(f"chown -R www-data:www-data {path}")


def create_test_page(path):

    index = os.path.join(path, "index.html")

    with open(index, "w") as f:
        f.write("""
<html>
<head><title>Сервер працює</title></head>
<body>
<h1>Вебсервер NGINX працює 🚀</h1>
</body>
</html>
""")


def create_nginx_config(server_name, root):

    config = f"""
server {{
    listen 80;
    server_name {server_name};

    root {root};
    index index.html;

    location / {{
        try_files $uri $uri/ =404;
    }}
}}
"""

    config_path = f"{NGINX_AVAILABLE}/{server_name}"

    with open(config_path, "w") as f:
        f.write(config)

    if not os.path.exists(f"{NGINX_ENABLED}/{server_name}"):
        run(f"ln -s {config_path} {NGINX_ENABLED}/")

    run("nginx -t")
    run("systemctl reload nginx")


def install_ssl(domain):

    print("\nВстановлення Certbot...")
    run("apt install certbot python3-certbot-nginx -y")

    run(f"certbot --nginx -d {domain}")


def check_site(host):

    print("\nПеревірка доступності сайту...")

    try:
        run(f"ping -c 2 {host}")
    except:
        print("Ping не вдався")

    try:
        run(f"curl -I http://{host}")
    except:
        print("HTTP перевірка не вдалася")


def create_systemd_service(name, workdir, exec_cmd):

    service = f"""
[Unit]
Description={name}
After=network.target

[Service]
User=www-data
WorkingDirectory={workdir}
ExecStart={exec_cmd}
Restart=always

[Install]
WantedBy=multi-user.target
"""

    path = f"/etc/systemd/system/{name}.service"

    with open(path, "w") as f:
        f.write(service)

    run("systemctl daemon-reload")
    run(f"systemctl enable {name}")
    run(f"systemctl start {name}")


def create_website():

    host = input("\nВведіть домен / IP / localhost: ").strip()

    root = input("Директорія сайту [/var/www/site]: ").strip()

    if root == "":
        root = "/var/www/site"

    create_directory(root)
    create_test_page(root)

    if host == "0.0.0.0":
        server_name = "_"
    else:
        server_name = host

    create_nginx_config(server_name, root)

    print("\nСайт успішно створено!")

    if is_domain(host):

        ssl = input("\nВстановити SSL через Let's Encrypt? (y/n): ")

        if ssl.lower() == "y":
            install_ssl(host)

    check_site(host)


def create_service():

    name = input("\nНазва сервісу: ")

    workdir = input("Робоча директорія: ")

    cmd = input("Команда запуску (ExecStart): ")

    create_systemd_service(name, workdir, cmd)

    print("\nSystemd сервіс створено!")


def menu():

    while True:

        print("""
==============================
ІНСТРУМЕНТ НАЛАШТУВАННЯ NGINX
==============================

1) Встановити NGINX
2) Створити сайт
3) Перевірити сайт
4) Створити systemd сервіс
5) Вийти
""")

        choice = input("Оберіть дію: ")

        if choice == "1":
            install_nginx()

        elif choice == "2":
            create_website()

        elif choice == "3":
            host = input("Введіть домен або IP: ")
            check_site(host)

        elif choice == "4":
            create_service()

        elif choice == "5":
            sys.exit()

        else:
            print("Невірний вибір!")


if __name__ == "__main__":

    if os.geteuid() != 0:
        print("Запустіть скрипт від root!")
        sys.exit(1)

    menu()
