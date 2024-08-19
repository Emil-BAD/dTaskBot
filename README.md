## DEVELOPMENT
TODO: Инструкция по развертыванию на локалке 

## PRODUCTION
### Список зависимостей:
  1. **gitlab-runner** 
  2. **docker** 
  3. **nginx** 
  4. **certbot + python3-certbot-nginx**

### Настройка gitlab-runner

>- Выдача прав раннеру к докеру
> ```shell
> sudo usermod -aG docker gitlab-runner
> ```
>- Выдача прав к папке /etc/nginx
> ```shell
> sudo chown -R gitlab-runner:gitlab-runner /etc/nginx
> ```
>- Выдача прав к папке /var/www
> ```shell
> sudo chown -R gitlab-runner:gitlab-runner /var/www
> ```
>
>- Заходим под пользователем раннера
> ```shell
> sudo su - gitlab-runner
> ```
>
>- Установите [node](https://nodejs.org/en/download/package-manager/all) и [yarn](https://classic.yarnpkg.com/lang/en/docs/install/)
> 
>- Перезапустите раннер
>
> ```shell
> sudo gitlab-runner restart
> ```

### Настройка docker
_Докер не нуждается в настройке_

### Настройка nginx
_Для настройки nginx используйте job=conf_nginx в gitlab-ci_

### Настройка certbot 
`Автообновление через crontab`
> ```shell
> sudo crontab -e
> ```
>- Вставьте строку ниже
> ```text
> 0 3 * * 0 /usr/bin/certbot renew --quiet --nginx && systemctl reload nginx
> ```