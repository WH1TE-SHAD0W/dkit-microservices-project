# flask app for product catalog
import json
from flask import Flask, request

app = Flask(__name__)

catalog = {'catalog': {
    "Apple-iPhone6S": {"make": "Apple", "model": "iPhone 6S", "price": 699.99},
    "Apple-iPhone6SPlus": {"make": "Apple", "model": "iPhone 6S Plus", "price": 799.99},
    "Apple-iPhone7": {"make": "Apple", "model": "iPhone 7", "price": 749.99},
    "Apple-iPhone7Plus": {"make": "Apple", "model": "iPhone 7 Plus", "price": 869.99}
}}

# route get-catalog, returns json
@app.route('/get-catalog')
def get_catalog():
    # return the catalog as json
    data = json.dumps(catalog)
    return data

# Route to add new product to catalog
@app.route('/add-product', methods=['POST'])
def add_product():
    # Add the new product to the catalog
    product = {
        "make": request.json['make'],
        "model": request.json['model'],
        "price": request.json['price']
    }
    key = request.json['make'] + '-' + request.json['model']
    catalog['catalog'][key] = product
    return {"status": "ok"}


if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=5000)
