const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
    console.log("Memulai deployment Sistem Verifikasi Ijazah Akademik...");

    const ContractFactory =
        await hre.ethers.getContractFactory("SistemVerifikasiIjazah");

    // Constructor tidak membutuhkan argumen
    const contract = await ContractFactory.deploy();

    await contract.waitForDeployment();

    const contractAddress = await contract.getAddress();

    // Ambil metadata jaringan dan block deployment yang sebenarnya.
    const network = await hre.ethers.provider.getNetwork();
    const deploymentTx = contract.deploymentTransaction();
    const receipt = deploymentTx ? await deploymentTx.wait() : null;
    const [deployer] = await hre.ethers.getSigners();

    console.log("Deployment berhasil!");
    console.log("Nama Smart Contract: SistemVerifikasiIjazah");
    console.log("Alamat kontrak:", contractAddress);
    console.log("Network:", hre.network.name);
    console.log("Chain ID:", Number(network.chainId));

    // Nama network ditulis dengan huruf depan kapital agar tampilan di UI
    // konsisten dengan deployment.json yang sudah ada.
    const networkLabel =
        hre.network.name.charAt(0).toUpperCase() + hre.network.name.slice(1);

    // Simpan informasi deployment ke deployment.json
    const deploymentData = {
        contractName: "SistemVerifikasiIjazah",
        address: contractAddress,
        network: networkLabel,
        chainId: Number(network.chainId),
        deploymentBlock: receipt ? receipt.blockNumber : null,
        admin: deployer ? deployer.address : null,
        deployedAt: new Date().toISOString(),
    };

    const deploymentPath = path.join(
        __dirname,
        "..",
        "deployment.json"
    );

    fs.writeFileSync(
        deploymentPath,
        JSON.stringify(deploymentData, null, 2)
    );

    console.log("Informasi deployment berhasil disimpan ke deployment.json");
}

main().catch((error) => {
    console.error("Deployment gagal:", error);
    process.exitCode = 1;
});
