# Flask app to display data from product-admin-svc
from flask import Flask, render_template, request
import requests

app = Flask(__name__)

# Route to display add-product page
@app.route('/add-product-page')
def add_product_page():
    # Render the add-product HTML template
    return render_template('add-product.html.j2')

# Route to handle adding a product
@app.route('/add-product', methods=['POST'])
def add_product():
    # Add the new product to the catalog
    product = {
        "make": request.form['make'],
        "model": request.form['model'],
        "price": request.form['price']
    }
    # Send product data to the catalog service
    requests.post('http://catalog:5000/add-product', json=product, timeout=5)
    return "Success"

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
