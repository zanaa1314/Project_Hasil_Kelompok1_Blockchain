const fs = require("fs");
const path = require("path");

const artifactPath = path.join(
    __dirname,
    "..",
    "artifacts",
    "contracts",
    "SistemVerifikasiIjazah.sol",
    "SistemVerifikasiIjazah.json"
);
const outputPath = path.join(__dirname, "..", "contracts", "contract.json");

if (!fs.existsSync(artifactPath)) {
    console.error(
        "Artifact tidak ditemukan. Jalankan `npx hardhat compile` terlebih dahulu."
    );
    process.exit(1);
}

const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
fs.writeFileSync(outputPath, JSON.stringify(artifact, null, 2) + "\n");

console.log("ABI fallback diperbarui:", outputPath);
