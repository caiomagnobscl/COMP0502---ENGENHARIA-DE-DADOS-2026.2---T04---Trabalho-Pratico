db.getSiblingDB("admin").createUser({
  user: "etl",
  pwd: "etl_ufs_2026",
  roles: [{ role: "read", db: "universidade" }]
});
