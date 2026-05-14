import os
from flask import Flask, render_template, request, jsonify
from web3 import Web3
from solcx import compile_source, install_solc, set_solc_version

app = Flask(__name__)

# --- Blockchain Setup ---
w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
w3.eth.default_account = w3.eth.accounts[0]

# Compile and Deploy
install_solc("0.8.0")
set_solc_version("0.8.0")

with open("contract.sol", "r") as f:
    contract_source = f.read()

compiled_sol = compile_source(contract_source, output_values=["abi", "bin"])
contract_id, contract_interface = compiled_sol.popitem()

LogisticsContract = w3.eth.contract(abi=contract_interface['abi'], bytecode=contract_interface['bin'])
tx_hash = LogisticsContract.constructor().transact()
tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
contract = w3.eth.contract(address=tx_receipt.contractAddress, abi=contract_interface['abi'])

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/ship', methods=['POST'])
def ship():
    data = request.json
    secret_hash = w3.keccak(text=data['secret'])
    tx = contract.functions.createShipment(
        data['desc'], data['phone'], data['loc'], int(data['eta']), secret_hash
    ).transact()
    w3.eth.wait_for_transaction_receipt(tx)
    return jsonify({"status": "Success"})

@app.route('/api/update', methods=['POST'])
def update():
    data = request.json
    tx = contract.functions.updateLogistics(
        int(data['id']), data['loc'], int(data['eta']), int(data['status'])
    ).transact()
    w3.eth.wait_for_transaction_receipt(tx)
    return jsonify({"status": "Updated"})

@app.route('/api/verify', methods=['POST'])
def verify():
    data = request.json
    try:
        tx = contract.functions.verifyDelivery(int(data['id']), data['secret']).transact()
        w3.eth.wait_for_transaction_receipt(tx)
        return jsonify({"status": "Verified"})
    except Exception as e:
        return jsonify({"status": "Error", "message": "Incorrect PIN"}), 400

@app.route('/api/list', methods=['GET'])
def list_shipments():
    shipments = contract.functions.getAllShipments().call()
    formatted = []
    stats = {"total": 0, "pending": 0, "transit": 0, "delivered": 0}
    
    for s in shipments:
        stats["total"] += 1
        status_idx = s[5]
        if status_idx == 0: stats["pending"] += 1
        elif status_idx == 1: stats["transit"] += 1
        else: stats["delivered"] += 1
        
        formatted.append({
            "id": s[0], "desc": s[1], "phone": s[2], "loc": s[3],
            "eta": s[4], "status": status_idx
        })
    
    success_rate = (stats["delivered"] / stats["total"] * 100) if stats["total"] > 0 else 0
    return jsonify({"shipments": formatted, "stats": stats, "success_rate": round(success_rate, 2)})

if __name__ == '__main__':
    app.run(debug=True)