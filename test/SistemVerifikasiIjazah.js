const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("SistemVerifikasiIjazah", function () {
  const NOMOR = "IJZ-001";
  const NAMA = "Budi Santoso";
  const NIM = "12345678";
  const PRODI = "Teknik Informatika";
  const TAHUN = 2026;

  async function deployFixture() {
    const [admin, pemilik, lain] = await ethers.getSigners();
    const Contract = await ethers.getContractFactory("SistemVerifikasiIjazah");
    const contract = await Contract.deploy();
    await contract.waitForDeployment();
    return { contract, admin, pemilik, lain };
  }

  async function issueFixture() {
    const fixture = await deployFixture();
    await fixture.contract
      .connect(fixture.admin)
      .tambahIjazah(
        NAMA,
        NIM,
        PRODI,
        NOMOR,
        TAHUN,
        fixture.pemilik.address
      );
    return fixture;
  }

  it("menetapkan deployer sebagai admin", async function () {
    const { contract, admin } = await deployFixture();

    expect(await contract.admin()).to.equal(admin.address);
    expect(await contract.validasiPengguna(admin.address)).to.equal(true);
  });

  it("menerbitkan ijazah dan mint NFT kepada pemilik", async function () {
    const { contract, admin, pemilik } = await deployFixture();

    await expect(
      contract
        .connect(admin)
        .tambahIjazah(NAMA, NIM, PRODI, NOMOR, TAHUN, pemilik.address)
    )
      .to.emit(contract, "IjazahDitambahkan")
      .withArgs(NOMOR, NAMA, 1n);

    expect(await contract.getTokenId(NOMOR)).to.equal(1n);
    expect(await contract.getOwner(1n)).to.equal(pemilik.address);

    const data = await contract.lihatDataIjazah(NOMOR);
    expect(data[0]).to.equal(NAMA);
    expect(data[1]).to.equal(NIM);
    expect(data[2]).to.equal(PRODI);
    expect(data[3]).to.equal(NOMOR);
    expect(data[4]).to.equal(BigInt(TAHUN));
  });

  it("menolak nomor ijazah duplikat", async function () {
    const { contract, admin, pemilik } = await issueFixture();

    await expect(
      contract
        .connect(admin)
        .tambahIjazah(NAMA, NIM, PRODI, NOMOR, TAHUN, pemilik.address)
    ).to.be.revertedWith("Nomor ijazah sudah terdaftar");
  });

  it("menolak penerbitan oleh non-admin", async function () {
    const { contract, lain, pemilik } = await deployFixture();

    await expect(
      contract
        .connect(lain)
        .tambahIjazah(NAMA, NIM, PRODI, NOMOR, TAHUN, pemilik.address)
    ).to.be.revertedWith("Hanya admin yang dapat mengakses");
  });

  it("memverifikasi ijazah yang valid", async function () {
    const { contract } = await issueFixture();

    expect(await contract.cekKeaslianData(NOMOR)).to.equal(true);

    const [terdaftar, dicabut, valid] = await contract.statusIjazah(NOMOR);
    expect(terdaftar).to.equal(true);
    expect(dicabut).to.equal(false);
    expect(valid).to.equal(true);
  });

  it("mencabut ijazah dan menonaktifkan verifikasi", async function () {
    const { contract, admin } = await issueFixture();
    const alasan = "Kesalahan data akademik";

    await expect(contract.connect(admin).cabutIjazah(NOMOR, alasan))
      .to.emit(contract, "IjazahDicabut")
      .withArgs(NOMOR, admin.address, alasan);

    expect(await contract.cekKeaslianData(NOMOR)).to.equal(false);

    const [terdaftar, dicabut, valid] = await contract.statusIjazah(NOMOR);
    expect(terdaftar).to.equal(true);
    expect(dicabut).to.equal(true);
    expect(valid).to.equal(false);

    await expect(contract.cetakIjazah(NOMOR)).to.be.revertedWith(
      "Ijazah sudah dicabut dan tidak valid"
    );
  });

  it("menolak pencabutan oleh non-admin", async function () {
    const { contract, lain } = await issueFixture();

    await expect(
      contract.connect(lain).cabutIjazah(NOMOR, "Alasan apa pun")
    ).to.be.revertedWith("Hanya admin yang dapat mengakses");
  });

  it("menolak pencabutan kedua", async function () {
    const { contract, admin } = await issueFixture();

    await contract.connect(admin).cabutIjazah(NOMOR, "Alasan pertama");

    await expect(
      contract.connect(admin).cabutIjazah(NOMOR, "Alasan kedua")
    ).to.be.revertedWith("Ijazah sudah dicabut");
  });

  it("mengembalikan status tidak terdaftar untuk nomor yang tidak ada", async function () {
    const { contract } = await deployFixture();

    expect(await contract.cekKeaslianData("TIDAK-ADA")).to.equal(false);

    const [terdaftar, dicabut, valid] = await contract.statusIjazah("TIDAK-ADA");
    expect(terdaftar).to.equal(false);
    expect(dicabut).to.equal(false);
    expect(valid).to.equal(false);

    await expect(contract.lihatDataIjazah("TIDAK-ADA")).to.be.revertedWith(
      "Data ijazah tidak ditemukan"
    );
    await expect(contract.getTokenId("TIDAK-ADA")).to.be.revertedWith(
      "Ijazah tidak ditemukan"
    );
  });

  it("menolak data wajib yang kosong", async function () {
    const { contract, admin, pemilik } = await deployFixture();

    await expect(
      contract
        .connect(admin)
        .tambahIjazah("", NIM, PRODI, NOMOR, TAHUN, pemilik.address)
    ).to.be.revertedWith("Nama wajib diisi");
  });
});
