require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

module.exports = {
  solidity: {
    version: "0.8.34",
    settings: {
      evmVersion: "cancun",

      modelChecker: {
        engine: "chc",
        targets: [
          "assert",
          "underflow",
          "overflow",
          "divByZero",
          "outOfBounds",
        ],
        timeout: 20000,
      },
    },
  },

  networks: {
    sepolia: {
      url: process.env.SEPOLIA_RPC_URL,
      chainId: 11155111,
      accounts: [process.env.DEPLOYER_PRIVATE_KEY],
    },
  },

  etherscan: {
    // Etherscan API V2 memakai satu key untuk semua jaringan.
    apiKey: process.env.ETHERSCAN_API_KEY || "",
  },
};
