// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Public report-hash attestations on Base Sepolia.
contract ReportRegistry {
    mapping(bytes32 => mapping(address => bool)) public attested;
    event ReportAttested(bytes32 indexed reportHash, address indexed attester);

    constructor() {
        require(block.chainid == 84532, "Base Sepolia only");
    }

    function attest(bytes32 reportHash) external {
        require(block.chainid == 84532, "Base Sepolia only");
        require(reportHash != bytes32(0), "Empty hash");
        require(!attested[reportHash][msg.sender], "Already attested");
        attested[reportHash][msg.sender] = true;
        emit ReportAttested(reportHash, msg.sender);
    }
}
