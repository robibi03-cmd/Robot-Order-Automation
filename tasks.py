from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive

import shutil
import os
shutil.rmtree("output", ignore_errors=True)
os.makedirs("output/receipts", exist_ok=True)
os.makedirs("output/screenshots", exist_ok=True)

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    """
    browser.configure(slowmo=100)
    open_robot_order_website()
    close_annoying_modal()
    orders = get_orders()
    
    for row in orders:
        fill_the_form(row)
        page = browser.page()
        page.click("#preview")
        submit_order()
        pdf_file = store_receipt_as_pdf(row['Order number'])
        screenshot = screenshot_robot(row['Order number'])
        embed_screenshot_to_receipt(screenshot, pdf_file)
        go_to_order_another_robot()
        close_annoying_modal()
    archive_receipts()
    
def open_robot_order_website():
    """Apre il browser e naviga al sito degli ordini"""
    browser.goto("https://robotsparebinindustries.com/#/robot-order")

def close_annoying_modal():
    """Chiude il popup 'Build and order your robot'"""
    page = browser.page()
    page.click("text=OK")

def get_orders():
    """Scarica il file CSV, lo legge e lo restituisce come tabella"""
    http = HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True)
    
    tables = Tables()
    orders = tables.read_table_from_csv("orders.csv")
    return orders

def store_receipt_as_pdf(order_number):
    """Salva la ricevuta in un file PDF e restituisce il percorso del file"""
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()
    pdf = PDF()
    pdf_path = f"output/receipts/receipt_{order_number}.pdf"
    pdf.html_to_pdf(receipt_html, pdf_path)
    return pdf_path

def screenshot_robot(order_number):
    """Cattura lo screenshot del robot ordinato"""
    page = browser.page()
    screenshot_path = f"output/screenshots/robot_{order_number}.png"
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    return screenshot_path

def embed_screenshot_to_receipt(screenshot, pdf_file):
    """Aggiunge l'immagine al file PDF della ricevuta"""
    pdf = PDF()
    pdf.add_files_to_pdf(
        files=[screenshot],
        target_document=pdf_file,
        append=True 
    )

def go_to_order_another_robot():
    """Clicca sul bottone per fare un nuovo ordine"""
    page = browser.page()
    page.click("button:text('Order another robot')")

def fill_the_form(order):
    page = browser.page()
    page.wait_for_selector("#head")
    page.select_option("#head", str(order["Head"]))
    page.click(f"input[type='radio'][name='body'][value='{order['Body']}']")
    page.fill("input[type='number']", str(order["Legs"]))
    page.fill("#address", str(order["Address"]))

def submit_order():
    page = browser.page()
    while True:
        page.click("#order")
        try:
            page.wait_for_selector("#receipt", timeout=5000)
            break 
        except:
            if page.query_selector(".alert-danger"):
                continue

def archive_receipts():
    """Crea un archivio ZIP con tutte le ricevute PDF"""
    lib = Archive()
    lib.archive_folder_with_zip(
        folder="output/receipts", 
        archive_name="output/receipts.zip"
    )