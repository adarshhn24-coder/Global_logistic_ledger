// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract LogisticsLedger {
    enum Status { Pending, InTransit, Delivered }

    struct Shipment {
        uint256 id;
        string description;
        string phoneNumber;
        string location;
        uint256 deliveryETA;
        Status status;
        address carrier;
        bytes32 secretHash;
        uint256 createdAt;
    }

    mapping(uint256 => Shipment) public shipments;
    uint256 public shipmentCount;

    event ShipmentLog(uint256 indexed id, string location, Status status, uint256 timestamp);

    function createShipment(string memory _desc, string memory _phone, string memory _loc, uint256 _eta, bytes32 _hash) public {
        shipmentCount++;
        shipments[shipmentCount] = Shipment(
            shipmentCount, _desc, _phone, _loc, _eta, Status.Pending, msg.sender, _hash, block.timestamp
        );
        emit ShipmentLog(shipmentCount, _loc, Status.Pending, block.timestamp);
    }

    function updateLogistics(uint256 _id, string memory _newLoc, uint256 _newEta, Status _status) public {
        Shipment storage s = shipments[_id];
        s.location = _newLoc;
        s.deliveryETA = _newEta;
        s.status = _status;
        emit ShipmentLog(_id, _newLoc, _status, block.timestamp);
    }

    function verifyDelivery(uint256 _id, string memory _secret) public {
        Shipment storage s = shipments[_id];
        require(keccak256(abi.encodePacked(_secret)) == s.secretHash, "Invalid Secret Pin");
        s.status = Status.Delivered;
        s.location = "Final Destination";
        emit ShipmentLog(_id, s.location, Status.Delivered, block.timestamp);
    }

    function getAllShipments() public view returns (Shipment[] memory) {
        Shipment[] memory all = new Shipment[](shipmentCount);
        for (uint i = 1; i <= shipmentCount; i++) {
            all[i-1] = shipments[i];
        }
        return all;
    }
}