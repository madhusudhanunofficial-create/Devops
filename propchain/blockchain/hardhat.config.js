require("@nomicfoundation/hardhat-toolbox");

// Polygon Mumbai (80001) was sunset; Amoy (80002) is the current Polygon testnet.
module.exports = {
  solidity: "0.8.24",
  networks: {
    amoy: {
      url: process.env.POLYGON_RPC_URL || "https://rpc-amoy.polygon.technology/",
      chainId: 80002,
      accounts: process.env.POLYGON_PRIVATE_KEY ? [process.env.POLYGON_PRIVATE_KEY] : [],
    },
  },
};

