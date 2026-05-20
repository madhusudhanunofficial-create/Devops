const hre = require("hardhat");

async function main() {
  const Factory = await hre.ethers.getContractFactory("PropChainRegistry");
  const c = await Factory.deploy();
  await c.waitForDeployment();
  const addr = await c.getAddress();
  console.log("PropChainRegistry deployed to:", addr);
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});

