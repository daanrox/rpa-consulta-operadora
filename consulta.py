import os
import re
import sys
import time
from datetime import datetime

from anticaptchaofficial.recaptchav2proxyless import recaptchaV2Proxyless
from selenium import webdriver
from selenium.common.exceptions import (NoAlertPresentException,
                                        TimeoutException,
                                        UnexpectedAlertPresentException)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

URL = "https://consultanumero.abrtelecom.com.br/consultanumero/consulta/consultaHistoricoRecenteCtg"

MAX_FALHAS_SEGUIDAS = 5


class ErroFatal(Exception):
    pass


def _parse_date(text):
    try:
        return datetime.strptime(text.strip(), "%d/%m/%Y %H:%M")
    except ValueError:
        try:
            return datetime.strptime(text.strip(), "%d/%m/%Y")
        except ValueError:
            return None


def melhor_operadora(rows):
    best, best_date = None, None
    for cols in rows:
        if len(cols) < 2 or not cols[1].strip():
            continue
        d = _parse_date(cols[3]) if len(cols) > 3 else None
        if d and (best_date is None or d >= best_date):
            best, best_date = cols[1].strip(), d
    if best:
        return best
    for cols in rows:
        if len(cols) >= 2 and cols[1].strip():
            return cols[1].strip()
    return ""


def read_results():
    try:
        with open(path("resultado.txt"), "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    out = []
    for line in lines:
        if "|" in line:
            num, op = line.split("|", 1)
            out.append((num.strip(), op.strip()))
    return out


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def path(name):
    return os.path.join(base_dir(), name)


def read_key():
    try:
        with open(path("chave.txt"), "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def read_numbers():
    try:
        with open(path("lista.txt"), "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return []
    numbers = []
    for line in lines:
        digits = re.sub(r"\D", "", line)
        if digits:
            numbers.append(digits)
    return numbers


class Consultor:
    def __init__(self, api_key, on_status=None, should_stop=None):
        self.api_key = api_key
        self.on_status = on_status or (lambda msg: None)
        self.should_stop = should_stop or (lambda: False)
        self.driver = None

    def open_browser(self):
        options = Options()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()), options=options)

    def close_browser(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    def solve_captcha(self):
        sitekey = self.driver.find_element(
            By.CSS_SELECTOR, ".g-recaptcha").get_attribute("data-sitekey")
        solver = recaptchaV2Proxyless()
        solver.set_verbose(0)
        solver.set_key(self.api_key)
        solver.set_website_url(URL)
        solver.set_website_key(sitekey)
        token = solver.solve_and_return_solution()
        if token == 0:
            err = str(solver.err_string)
            low = err.lower()
            if "balance" in low:
                raise ErroFatal("O saldo do Anti-Captcha acabou.")
            if "key" in low or "account" in low:
                raise ErroFatal(f"Problema com a chave do Anti-Captcha ({err}). Confira o chave.txt.")
            raise RuntimeError(f"Anti-Captcha: {err}")
        return token

    def pop_alert(self):
        try:
            alert = self.driver.switch_to.alert
            text = alert.text
            alert.accept()
            return text
        except NoAlertPresentException:
            return None

    def consultar(self, numero):
        d = self.driver
        d.get(URL)
        wait = WebDriverWait(d, 20)
        campo = wait.until(EC.visibility_of_element_located((By.ID, "tn_0")))
        campo.clear()
        campo.send_keys(numero)

        token = self.solve_captcha()
        d.execute_script(
            "var t = document.getElementById('g-recaptcha-response');"
            "t.style.display = 'block'; t.value = arguments[0]; t.innerHTML = arguments[0];"
            "if (typeof recaptcha_callback === 'function') { recaptcha_callback(); }",
            token)
        d.execute_script("document.getElementById('idSubmit').removeAttribute('disabled');")
        d.execute_script("document.getElementById('idSubmit').click();")

        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                alert_text = self.pop_alert()
                if alert_text:
                    raise RuntimeError(alert_text)
                rows = d.find_elements(By.CSS_SELECTOR, "#resultado tbody tr")
                if rows:
                    data = []
                    for tr in rows:
                        cols = [td.text.strip() for td in tr.find_elements(By.TAG_NAME, "td")]
                        if cols:
                            data.append(cols)
                    if data:
                        return data
            except UnexpectedAlertPresentException:
                self.pop_alert()
            time.sleep(0.5)
        return []

    def browser_alive(self):
        if not self.driver:
            return False
        try:
            self.driver.title
            return True
        except UnexpectedAlertPresentException:
            return True
        except Exception:
            return False

    def restart_browser(self):
        self.close_browser()
        self.open_browser()

    def run(self, numeros, on_progress, on_result, on_fail):
        total = len(numeros)
        seguidas = 0
        self.open_browser()
        try:
            for i, numero in enumerate(numeros):
                if self.should_stop():
                    break
                on_progress(i, total)
                self.on_status(f"Consultando {i + 1}/{total}: {numero}")
                for tentativa in (1, 2):
                    try:
                        operadora = melhor_operadora(self.consultar(numero))
                        if operadora:
                            on_result(numero, operadora)
                        else:
                            on_fail(numero, "sem resultado")
                        seguidas = 0
                        break
                    except ErroFatal as e:
                        return str(e)
                    except Exception as e:
                        if tentativa == 1 and not self.browser_alive():
                            self.on_status("O Chrome fechou. Reabrindo...")
                            try:
                                self.restart_browser()
                            except Exception as e2:
                                return f"Não foi possível reabrir o Chrome: {e2}"
                            continue
                        motivo = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
                        on_fail(numero, motivo)
                        seguidas += 1
                        if seguidas >= MAX_FALHAS_SEGUIDAS:
                            return (f"{seguidas} falhas seguidas. Pode ser bloqueio do site, "
                                    f"internet ou problema no Anti-Captcha. Último erro: {motivo}")
                        break
            on_progress(total if not self.should_stop() else 0, total)
            return None
        finally:
            self.close_browser()
