import os
from dotenv import load_dotenv
import glob
import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
import time

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders


load_dotenv()

URL = os.getenv('URL')
USUARIO = os.getenv('USER_AUTO')
PASS = os.getenv('PASS')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
NAME = os.getenv('NOMBRE')
FIRMA = os.getenv('FIRMA')

firefox_options = Options()
firefox_options.set_preference("browser.download.folderList", 2)
firefox_options.set_preference("browser.download.dir", BASE_DIR)
firefox_options.set_preference("browser.helperApps.neverAsk.saveToDisk", "application/pdf")
firefox_options.set_preference("pdfjs.disabled", True)

meses = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12
}

try:
    driver = webdriver.Firefox(options=firefox_options)
    driver.get(URL)
    
    wait = WebDriverWait(driver, 10)

    # Buscar y rellenar campo usuario
    campo_usuario = wait.until(
        EC.element_to_be_clickable((By.NAME, "usuLdap"))
    )
    campo_usuario.click()
    campo_usuario.send_keys(USUARIO)
    
    campo_pass = wait.until(
        EC.element_to_be_clickable((By.NAME, "pwLdap"))
    )
    campo_pass.click()
    campo_pass.send_keys(PASS)

    wait.until(
        EC.element_to_be_clickable((By.XPATH, "//div[@class='default_XButton' and @title='Ingresar al módulo.']"))
    ).click()

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[contains(@class,'default_XButton') and .//div[text()='Aceptar']]")
        )
    ).click()

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[contains(@class,'default_XButton') and .//div[contains(@style,'background-image') and contains(@style,'IMG/rhrepatg.png')]]")
        )
    ).click()

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[contains(@class,'default_XButton') and .//div[contains(@style,'rhcompag.png')]]")
        )
    ).click()

    periodo = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[@style[contains(.,'left: 320px; top: 180px;')]]//input")
        )
    ).get_attribute("value")

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//div[contains(@class,'default_XButton') and @title='Generar']")
        )
    ).click()

    timeout = 60  # máximo 60 segundos
    end_time = time.time() + timeout
    
    try:
        while time.time() < end_time:
            pdfs = glob.glob(os.path.join(BASE_DIR, "*.pdf"))
            if pdfs and not any(f.endswith(('.part', '.crdownload')) for f in os.listdir(BASE_DIR)):
                break
            time.sleep(0.5)
    except Exception as e:
        print("Error en el bucle de espera de descarga:", e)
    finally:
        driver.quit()

    driver.quit()

    pdfs = glob.glob(os.path.join(BASE_DIR, "*.pdf"))

    # Ordenar por fecha de modificación (el último primero)
    pdfs.sort(key=os.path.getmtime, reverse=True)
    ultimo_pdf = pdfs[0]
    
    n_base = "{0}.{1}_{2}.pdf"

    _, mes, quincena = periodo.split('-')

    quincena = '0'+quincena
    mes = meses[mes.lower()]

    nombre_a = n_base.format(mes, NAME, quincena)
    print(nombre_a)
    ruta_pdf = os.path.join(BASE_DIR, nombre_a)
    
    # Renombrar
    os.rename(ultimo_pdf, ruta_pdf)
    print(f"Archivo guardado en: {ruta_pdf}")

    # Enviar correo
    remitente = USUARIO+"@eafit.edu.co"
    destinatario = "colillas@siata.gov.co"
    asunto = "Comprobante de pago"
    cuerpo = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; color: #333; font-size: 14px; }}
                p {{ margin: 0 0 10px 0; }}
                .no-space {{ margin-top: 0; }}
            </style>
        </head>
        <body>
            <p>Buen día,</p>
            <p>Adjunto colilla de pago</p>
            <p style="margin-bottom: 0;">Cordial saludo,</p>
            <p class="no-space">{FIRMA}</p>
        </body>
        </html>
    """ 
    # Crear mensaje
    msg = MIMEMultipart()
    msg['From'] = remitente
    msg['To'] = destinatario
    msg['Subject'] = asunto
    msg.attach(MIMEText(cuerpo, 'html'))

    # Adjuntar PDF
    with open(ruta_pdf, "rb") as adjunto:
        parte = MIMEBase('application', 'octet-stream')
        parte.set_payload(adjunto.read())
        encoders.encode_base64(parte)
        parte.add_header('Content-Disposition', f'attachment; filename={os.path.basename(nombre_a)}')
        msg.attach(parte)

    # Enviar correo
    try:
        servidor = smtplib.SMTP('smtp.office365.com', 587)
        servidor.starttls()
        servidor.login(remitente, PASS)
        servidor.send_message(msg)
        servidor.quit()
        print(f"Correo enviado a {destinatario}")
    except Exception as e:
        print(f"Error al enviar el correo: {e}")

except Exception as e:
    print(f"Error: {e}")
