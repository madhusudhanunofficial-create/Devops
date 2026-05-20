// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract PropChainRegistry {
    enum RiskLevel { LOW, MEDIUM, HIGH }
    
    struct VerificationRecord {
        string propertyId;
        bytes32 documentHash;
        bytes32 courtTrailHash;
        bytes32 encumbranceHash;
        uint8 riskScore;
        RiskLevel riskLevel;
        string outputLanguage;
        uint256 timestamp;
        address verifier;
        bool exists;
    }
    
    mapping(string => VerificationRecord[]) private records;
    mapping(string => VerificationRecord) private latestRecord;
    
    event VerificationStored(
        string indexed propertyId,
        bytes32 documentHash,
        uint8 riskScore,
        RiskLevel riskLevel,
        uint256 timestamp
    );
    
    function storeVerification(
        string memory propertyId,
        bytes32 documentHash,
        bytes32 courtTrailHash,
        bytes32 encumbranceHash,
        uint8 riskScore,
        RiskLevel riskLevel,
        string memory outputLanguage
    ) public {
        VerificationRecord memory record = VerificationRecord({
            propertyId: propertyId,
            documentHash: documentHash,
            courtTrailHash: courtTrailHash,
            encumbranceHash: encumbranceHash,
            riskScore: riskScore,
            riskLevel: riskLevel,
            outputLanguage: outputLanguage,
            timestamp: block.timestamp,
            verifier: msg.sender,
            exists: true
        });
        records[propertyId].push(record);
        latestRecord[propertyId] = record;
        emit VerificationStored(
            propertyId, documentHash, riskScore, riskLevel, block.timestamp
        );
    }
    
    function getVerification(string memory propertyId) 
        public view returns (VerificationRecord memory) {
        require(latestRecord[propertyId].exists, "Property not found");
        return latestRecord[propertyId];
    }
    
    function verifyHash(string memory propertyId, bytes32 hash) 
        public view returns (bool) {
        if (!latestRecord[propertyId].exists) return false;
        return latestRecord[propertyId].documentHash == hash;
    }
    
    function getHistory(string memory propertyId) 
        public view returns (VerificationRecord[] memory) {
        return records[propertyId];
    }
}

