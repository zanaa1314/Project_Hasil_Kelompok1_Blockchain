const hre = require("hardhat");
const deployment = require("../deployment.json");

async function main() {
    if (!deployment.address) {
        throw new Error("Alamat kontrak tidak ditemukan pada deployment.json.");
    }

    console.log("Memverifikasi kontrak pada", hre.network.name, "...");
    console.log("Alamat kontrak:", deployment.address);

    // SistemVerifikasiIjazah tidak memiliki argumen constructor.
    await hre.run("verify:verify", {
        address: deployment.address,
        constructorArguments: [],
    });

    console.log("Verifikasi selesai. Periksa hasilnya di block explorer.");
}

main().catch((error) => {
    console.error("Verifikasi gagal:", error.message || error);
    process.exitCode = 1;
});
