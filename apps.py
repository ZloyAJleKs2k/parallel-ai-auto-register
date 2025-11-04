import time
import imaplib
import email
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Customization
GMAIL_USER = " your gmail"
GMAIL_PASS = " your App Password"  # Using App Password!
WEBSITE_URL = "https://platform.parallel.ai/login"

# Customization ChromeDriver
chrome_options = Options()
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)
chrome_options.add_argument("--start-maximized")

driver_path = "C:/WebDriver/chromedriver.exe"  # or just "chromedriver"
service = Service(driver_path)
driver = webdriver.Chrome(service=service, options=chrome_options)

wait = WebDriverWait(driver, 10)

# Function to get a link from an email
def get_confirmation_link():
    start_time = time.time()
    timeout = 60 * 5  # 5 minutes

    print(f"[*] Начинаем поиск письма от platform@notifications.parallel.ai с темой 'Log in to Parallel Web Systems'")
    time.sleep(3)
    while time.time() - start_time < timeout:
        try:
            print("[*] Подключение к Gmail IMAP...")
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(GMAIL_USER, GMAIL_PASS)
            mail.select("inbox")
            print("[*] Подключено успешно")

            status, all_messages = mail.search(None, 'FROM', '"platform@notifications.parallel.ai"')

            if status == 'OK' and all_messages[0]:
                email_ids = all_messages[0].split()
                print(f"[*] Найдено {len(email_ids)} писем от этого отправителя")

                for email_id in reversed(email_ids[-5:]):
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status == 'OK':
                        for response_part in msg_data:
                            if isinstance(response_part, tuple):
                                msg = email.message_from_bytes(response_part[1])
                                subject = msg.get("Subject", "")
                                sender = msg.get("From", "")
                                print(f"[*] Проверяем письмо: Отправитель={sender}, Тема={subject}")

                                if "Log in to Parallel Web Systems" in subject:
                                    print("[*] Найдено нужное письмо! Извлекаем ссылку...")

                                    body = ""
                                    if msg.is_multipart():
                                        for part in msg.walk():
                                            if part.get_content_type() == "text/html":
                                                try:
                                                    body = part.get_payload(decode=True).decode('utf-8')
                                                    break
                                                except:
                                                    try:
                                                        body = part.get_payload(decode=True).decode('windows-1251')
                                                        break
                                                    except:
                                                        continue
                                    else:
                                        try:
                                            body = msg.get_payload(decode=True).decode('utf-8')
                                        except:
                                            try:
                                                body = msg.get_payload(decode=True).decode('windows-1251')
                                            except:
                                                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')



                                    pattern1 = r'href=["\']\s*(https://platform\.parallel\.ai/redirect\?to=https%3A%2F%2Fplatform\.parallel\.ai[^\s"\'>]+)'
                                    match1 = re.search(pattern1, body)

                                    if match1:
                                        link = match1.group(1)
                                        link = link.strip().replace('\r', '').replace('\n', '').replace('=\r',
                                                                                                        '').replace(
                                            '=\n', '')
                                        print(f"[✓] Найдена ссылка (метод 1): {link}")
                                        mail.logout()
                                        return link

                                    urls = re.findall(r'https://platform\.parallel\.ai[^\s"\'>]+', body)
                                    if urls:
                                        link = urls[0]
                                        link = link.strip().replace('\r', '').replace('\n', '').replace('=\r',
                                                                                                        '').replace(
                                            '=\n', '')
                                        print(f"[✓] Найдена ссылка (метод 2): {link}")
                                        mail.logout()
                                        return link

                                    pattern2 = r'<a[^>]*href=["\']\s*(https?://[^\s"\'>]+)[^>]*>[^<]*Sign in[^<]*</a>'
                                    match2 = re.search(pattern2, body, re.IGNORECASE)
                                    if match2:
                                        link = match2.group(1)
                                        link = link.strip().replace('\r', '').replace('\n', '').replace('=\r',
                                                                                                        '').replace(
                                            '=\n', '')
                                        print(f"[✓] Найдена ссылка (метод 3): {link}")
                                        mail.logout()
                                        return link

                                    print("[!] Ссылка не найдена в теле письма")
                                    print(f"[*] Фрагмент тела письма: {body[:1000]}...")
            else:
                print("[*] Писем от platform@notifications.parallel.ai не найдено")

            mail.logout()

        except Exception as e:
            print(f"[Ошибка IMAP] {e}")
            import traceback
            traceback.print_exc()

        print("[*] Ждём 10 секунд перед следующей попыткой...")
        time.sleep(10)

    print("[!] Время ожидания письма истекло")
    return None


def main():
    with open("gmail_variants.txt", "r") as f:
        emails = [line.strip() for line in f if line.strip()]

    processed_count = 0

    for idx, email_addr in enumerate(emails, 1):
        print(f"\n[+] [{idx}/{len(emails)}] Регистрируем: {email_addr}")

        try:
            global driver, wait
            restart_driver()

            driver.get(WEBSITE_URL)

            print("[*] Ищем кнопку 'Sign in with work email'...")
            sign_in_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Sign in with work email')]"))
            )
            sign_in_button.click()
            print("[✓] Кнопка нажата")

            print("[*] Ищем поле ввода email...")
            email_input = wait.until(
                EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Enter your email']"))
            )
            email_input.clear()
            email_input.send_keys(email_addr)
            print("[✓] Email введён")

            print("[*] Ищем кнопку 'Get login link'...")
            get_link_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Get login link')]"))
            )
            get_link_button.click()
            print("[✓] Кнопка 'Get login link' нажата")

            print("[*] Ожидаем письмо с подтверждением...")
            link = get_confirmation_link()
            if not link:
                print("[!] Не удалось получить ссылку. Пропускаем.")
                try:
                    driver.quit()
                except:
                    pass
                continue

            print(f"[*] Переход по ссылке: {link}")
            driver.get(link)

            print("[*] Ищем поле ввода организации...")
            org_input = wait.until(
                EC.presence_of_element_located((By.NAME, "org_name"))
            )
            org_input.clear()
            org_input.send_keys("Test")
            print("[✓] Название организации введено")

            print("[*] Ищем кнопку 'Create Organization'...")
            create_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Create Organization')]"))
            )
            create_button.click()
            print("[✓] Организация создана")
            time.sleep(10)
            print(f"[✓] Успешно зарегистрирован: {email_addr}")
            processed_count += 1

            print("[*] Закрываем браузер...")
            try:
                driver.quit()
            except:
                pass

            print(f"[*] Пауза 5 секунд перед следующей регистрацией...")
            time.sleep(5)

        except Exception as e:
            print(f"[!] Ошибка при регистрации {email_addr}: {e}")
            try:
                driver.quit()
            except:
                pass
            continue

    print(f"\n[✅] Обработано {processed_count} почт из {len(emails)}.")

# Driver restart function
def restart_driver():
    global driver, wait
    try:
        driver.quit()
    except:
        pass

    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--start-maximized")

    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-extensions")

    service = Service(driver_path)
    driver = webdriver.Chrome(service=service, options=chrome_options)
    wait = WebDriverWait(driver, 15)


if __name__ == "__main__":
    main()