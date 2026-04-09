#!/usr/bin/env node

import { faker } from "@faker-js/faker";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..", "..");
const ENV_PATH = path.join(ROOT, ".env.qa");
const OUT_DIR = path.join(ROOT, "docs", "seed-extracted", "POCUS workbook_xlsx_xml");

const TRACKER_PROGRAM_ID = "l2ID8Y8XC3M";
const PROGRAM_IDS = [
  "vIlDkm2XZ47",
  "sRT2req8SUi",
  "ZAoGcrlSMJ8",
  "UbTzr1GOEvp",
  "qd0vN0vV8G1",
  "fkKwvjpL9lL",
  "Ks8KD6s1E2M"
];
const DATASET_IDS = ["cvbuXhPaoXv", "kiRLtIkWxiT"];
const PREFERRED_ORG_UNIT = "GZhFMFsLCxH";
const MONTHS = [
  { label: "2026-01", start: "2026-01-01", end: "2026-01-31" },
  { label: "2026-02", start: "2026-02-01", end: "2026-02-28" },
  { label: "2026-03", start: "2026-03-01", end: "2026-03-31" }
];
const EVENTS_PER_MONTH = {
  "vIlDkm2XZ47": 4,
  "sRT2req8SUi": 6,
  "ZAoGcrlSMJ8": 3,
  "UbTzr1GOEvp": 3,
  "qd0vN0vV8G1": 5,
  "fkKwvjpL9lL": 5,
  "Ks8KD6s1E2M": 6
};

const args = new Set(process.argv.slice(2));
const APPLY = args.has("--apply");
const FORCE = args.has("--force");

faker.seed(20260326);

function loadEnv(filePath) {
  const env = {};
  for (const line of fs.readFileSync(filePath, "utf8").split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || !trimmed.includes("=")) {
      continue;
    }
    const [key, ...rest] = trimmed.split("=");
    env[key] = rest.join("=").trim().replace(/^['"]|['"]$/g, "");
  }
  return env;
}

const env = loadEnv(ENV_PATH);
const baseUrl = env.QA_DHIS2_URL.replace(/\/api\/?$/, "");
const auth = Buffer.from(`${env.QA_DHIS2_USERNAME}:${env.QA_DHIS2_PASSWORD}`).toString("base64");

async function api(pathname, options = {}) {
  const headers = {
    Authorization: `Basic ${auth}`,
    Accept: "application/json",
    ...options.headers
  };
  const response = await fetch(`${baseUrl}/api/${pathname.replace(/^\/+/, "")}`, {
    ...options,
    headers
  });
  const text = await response.text();
  let body;
  try {
    body = text ? JSON.parse(text) : {};
  } catch {
    body = { raw: text };
  }
  if (!response.ok) {
    const error = new Error(`HTTP ${response.status} ${response.statusText}`);
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return body;
}

function qs(params) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null) {
      continue;
    }
    search.set(key, String(value));
  }
  return search.toString();
}

function utcStamp() {
  return new Date().toISOString().replace(/:/g, "-").replace(/\.\d+Z$/, "Z");
}

function pickOrgUnit(items) {
  const orgUnits = items || [];
  return orgUnits.find((ou) => ou.id === PREFERRED_ORG_UNIT) || orgUnits[0] || null;
}

function randomDateInMonth(month) {
  const start = new Date(`${month.start}T00:00:00Z`);
  const end = new Date(`${month.end}T00:00:00Z`);
  return faker.date.between({ from: start, to: end }).toISOString().slice(0, 10);
}

function chooseOptionCode(options, fieldName) {
  if (!options.length) {
    return "";
  }
  const lower = fieldName.toLowerCase();
  const names = options.map((option) => option.name?.toLowerCase() || "");
  const codes = options.map((option) => option.code);

  if (names.includes("yes") && names.includes("no")) {
    return faker.helpers.weightedArrayElement([
      { weight: 6, value: options.find((option) => option.name === "Yes")?.code || codes[0] },
      { weight: 4, value: options.find((option) => option.name === "No")?.code || codes[1] || codes[0] }
    ]);
  }

  if (lower.includes("confidence") || lower.includes("satisfied") || lower.includes("supported")) {
    return options[options.length - faker.number.int({ min: 1, max: 2 })].code;
  }

  if (lower.includes("education")) {
    return faker.helpers.arrayElement(codes.slice(1));
  }

  return faker.helpers.arrayElement(codes);
}

function integerFromName(fieldName) {
  const lower = fieldName.toLowerCase();
  if (lower.includes("age")) {
    return faker.number.int({ min: 18, max: 44 });
  }
  if (lower.includes("years worked")) {
    return faker.number.int({ min: 1, max: 25 });
  }
  if (lower.includes("years served")) {
    return faker.number.int({ min: 1, max: 15 });
  }
  if (lower.includes("weeks")) {
    return faker.number.int({ min: 1, max: 12 });
  }
  if (lower.includes("months")) {
    return faker.number.int({ min: 1, max: 24 });
  }
  if (lower.includes("pregnanc")) {
    return faker.number.int({ min: 0, max: 7 });
  }
  if (lower.includes("children")) {
    return faker.number.int({ min: 0, max: 6 });
  }
  if (lower.includes("miscarriage")) {
    return faker.number.int({ min: 0, max: 3 });
  }
  if (lower.includes("cesarean")) {
    return faker.number.int({ min: 0, max: 4 });
  }
  if (lower.includes("visits")) {
    return faker.number.int({ min: 0, max: 6 });
  }
  if (lower.includes("study number")) {
    return faker.number.int({ min: 1000, max: 9999 });
  }
  return faker.number.int({ min: 0, max: 10 });
}

function positiveIntegerFromName(fieldName) {
  const lower = fieldName.toLowerCase();
  if (lower.includes("age")) {
    return faker.number.int({ min: 18, max: 44 });
  }
  if (lower.includes("years worked")) {
    return faker.number.int({ min: 1, max: 25 });
  }
  if (lower.includes("years served")) {
    return faker.number.int({ min: 1, max: 15 });
  }
  if (lower.includes("weeks")) {
    return faker.number.int({ min: 1, max: 12 });
  }
  if (lower.includes("months")) {
    return faker.number.int({ min: 1, max: 24 });
  }
  if (lower.includes("pregnanc")) {
    return faker.number.int({ min: 1, max: 7 });
  }
  if (lower.includes("children")) {
    return faker.number.int({ min: 1, max: 6 });
  }
  if (lower.includes("miscarriage")) {
    return faker.number.int({ min: 1, max: 3 });
  }
  if (lower.includes("cesarean")) {
    return faker.number.int({ min: 1, max: 4 });
  }
  if (lower.includes("visits")) {
    return faker.number.int({ min: 1, max: 6 });
  }
  if (lower.includes("study number")) {
    return faker.number.int({ min: 1000, max: 9999 });
  }
  return faker.number.int({ min: 1, max: 10 });
}

function textFromName(fieldName, eventDate) {
  const lower = fieldName.toLowerCase();
  if (lower.includes("patient study number")) {
    return `Q1-${eventDate.replace(/-/g, "")}-${faker.string.alphanumeric(4).toUpperCase()}`;
  }
  if (lower.includes("name of patient")) {
    return faker.person.fullName();
  }
  if (lower.includes("reviewer") || lower.includes("scanner")) {
    return faker.person.fullName();
  }
  if (lower.includes("address")) {
    return `${faker.location.streetAddress()}, ${faker.location.city()}`;
  }
  if (lower.includes("town") || lower.includes("village")) {
    return faker.location.city();
  }
  if (lower.includes("referred from where")) {
    return faker.helpers.arrayElement(["Peripheral clinic", "District hospital", "Community health post"]);
  }
  if (lower.includes("reason")) {
    return faker.helpers.arrayElement([
      "Routine antenatal assessment",
      "Abdominal pain and reduced fetal movement",
      "Bleeding in pregnancy",
      "Dating uncertainty"
    ]);
  }
  if (lower.includes("outcome story")) {
    return faker.lorem.sentences(2);
  }
  if (lower.includes("experience")) {
    return faker.lorem.sentences(2);
  }
  if (lower.includes("comparison") || lower.includes("preference") || lower.includes("narrative")) {
    return faker.lorem.sentence();
  }
  return faker.lorem.words({ min: 2, max: 5 });
}

function maybeValueForField(field, context) {
  const name = field.formName || field.name || field.shortName || "";
  const valueType = field.valueType;
  const options = field.optionSet?.options || [];

  if (options.length) {
    return chooseOptionCode(options, name);
  }

  if (valueType === "BOOLEAN") {
    return faker.datatype.boolean() ? "true" : "false";
  }
  if (valueType === "TRUE_ONLY") {
    return faker.datatype.boolean({ probability: 0.35 }) ? "true" : null;
  }
  if (valueType === "AGE") {
    return null;
  }
  if (valueType === "INTEGER_POSITIVE") {
    return String(positiveIntegerFromName(name));
  }
  if (valueType.startsWith("INTEGER")) {
    return String(integerFromName(name));
  }
  if (valueType === "NUMBER" || valueType === "PERCENTAGE") {
    return faker.number.float({ min: 0, max: 100, fractionDigits: 1 }).toString();
  }
  if (valueType === "DATE") {
    return context.eventDate;
  }
  if (valueType === "LONG_TEXT") {
    return textFromName(name, context.eventDate);
  }
  return textFromName(name, context.eventDate);
}

function buildEventDataValues(stage, eventDate) {
  const dataValues = [];
  const context = { eventDate };
  const sorted = [...(stage.programStageDataElements || [])].sort(
    (a, b) => (a.sortOrder || 0) - (b.sortOrder || 0)
  );
  for (const psde of sorted) {
    const field = psde.dataElement;
    const value = maybeValueForField(field, context);
    if (value === null || value === undefined || value === "") {
      continue;
    }
    dataValues.push({ dataElement: field.id, value });
  }
  return dataValues;
}

function buildDatasetValues(dataset, monthLabel) {
  const totals = {
    scans: faker.number.int({ min: 75, max: 160 }),
    referrals: faker.number.int({ min: 8, max: 35 }),
    cesareans: faker.number.int({ min: 3, max: 18 }),
    vaginal: faker.number.int({ min: 45, max: 120 })
  };
  const values = [];

  for (const dse of dataset.dataSetElements || []) {
    const field = dse.dataElement;
    const name = field.formName || field.name || "";
    const lower = name.toLowerCase();
    let value;

    if (dataset.id === "cvbuXhPaoXv") {
      if (lower.includes("vaginal deliveries")) value = totals.vaginal;
      else if (lower.includes("planned cesarean")) value = faker.number.int({ min: 4, max: 20 });
      else if (lower.includes("emergent cesarean")) value = faker.number.int({ min: 2, max: 14 });
      else if (lower.includes("hemorrhage")) value = faker.number.int({ min: 0, max: 8 });
      else if (lower.includes("nicu")) value = faker.number.int({ min: 0, max: 10 });
      else value = faker.number.int({ min: 0, max: 25 });
    } else {
      if (lower.includes("total ultrasound scans")) value = totals.scans;
      else if (lower.includes("referrals made")) value = totals.referrals;
      else if (lower.includes("specialist physician")) value = faker.number.int({ min: 0, max: Math.floor(totals.referrals * 0.5) });
      else if (lower.includes("hospital")) value = faker.number.int({ min: 0, max: Math.floor(totals.referrals * 0.5) });
      else if (lower.includes("additional imaging")) value = faker.number.int({ min: 0, max: Math.floor(totals.referrals * 0.4) });
      else if (lower.includes("cesareans due")) value = totals.cesareans;
      else if (lower.includes("fetal distress")) value = faker.number.int({ min: 0, max: Math.floor(totals.cesareans * 0.7) });
      else if (lower.includes("other cesareans")) value = faker.number.int({ min: 0, max: Math.floor(totals.cesareans * 0.6) });
      else if (lower.includes("detected complications")) value = faker.number.int({ min: 0, max: 12 });
      else value = faker.number.int({ min: 0, max: 25 });
    }

    values.push({
      dataElement: field.id,
      value: String(value),
      comment: `faker-q1-${monthLabel}`
    });
  }

  return values;
}

async function fetchProgram(programId) {
  const fields = [
    "id",
    "name",
    "programType",
    "organisationUnits[id,name]",
    "programStages[id,name,repeatable,programStageDataElements[compulsory,sortOrder,dataElement[id,name,formName,shortName,valueType,optionSet[id,name,options[code,name]]]]]"
  ].join(",");
  return api(`programs/${programId}.json?${qs({ fields })}`);
}

async function existingEventCount(programId, orgUnitId) {
  const payload = await api(
    `events.json?${qs({
      program: programId,
      orgUnit: orgUnitId,
      ouMode: "SELECTED",
      startDate: MONTHS[0].start,
      endDate: MONTHS[MONTHS.length - 1].end,
      paging: false,
      fields: "event"
    })}`
  );
  return Array.isArray(payload.events) ? payload.events.length : 0;
}

async function fetchDataset(datasetId) {
  const fields = [
    "id",
    "name",
    "periodType",
    "formType",
    "organisationUnits[id,name]",
    "dataSetElements[dataElement[id,name,formName,valueType,optionSet[id,name,options[code,name]]],categoryCombo[id,name]]"
  ].join(",");
  return api(`dataSets/${datasetId}.json?${qs({ fields })}`);
}

async function datasetHasValues(datasetId, orgUnitId, period) {
  const payload = await api(`dataValueSets.json?${qs({ dataSet: datasetId, orgUnit: orgUnitId, period })}`);
  return Array.isArray(payload.dataValues) ? payload.dataValues.length : 0;
}

async function createEventsForProgram(program) {
  const stage = (program.programStages || [])[0];
  const orgUnit = pickOrgUnit(program.organisationUnits);
  const plannedCount = EVENTS_PER_MONTH[program.id] || 3;
  const plannedTotal = plannedCount * MONTHS.length;
  const existingCount = await existingEventCount(program.id, orgUnit.id);
  const monthResults = [];

  if (existingCount >= plannedTotal && !FORCE) {
    return {
      type: "program",
      id: program.id,
      name: program.name,
      orgUnit: { id: orgUnit.id, name: orgUnit.name },
      stage: stage ? { id: stage.id, name: stage.name } : null,
      applied: APPLY,
      skipped: true,
      reason: `Existing Q1 event count ${existingCount} already meets or exceeds planned seed volume ${plannedTotal}`,
      months: []
    };
  }

  for (const month of MONTHS) {
    const events = [];
    for (let i = 0; i < plannedCount; i += 1) {
      const eventDate = randomDateInMonth(month);
      events.push({
        program: program.id,
        orgUnit: orgUnit.id,
        programStage: stage.id,
        eventDate,
        status: "COMPLETED",
        completedDate: eventDate,
        dataValues: buildEventDataValues(stage, eventDate)
      });
    }

    let responseBody = null;
    if (APPLY) {
      responseBody = await api("events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ events })
      });
    }

    monthResults.push({
      month: month.label,
      eventCount: events.length,
      orgUnit: { id: orgUnit.id, name: orgUnit.name },
      sampleEvent: events[0],
      importSummary: responseBody
    });
  }

  return {
    type: "program",
    id: program.id,
    name: program.name,
    orgUnit: pickOrgUnit(program.organisationUnits),
    stage: stage ? { id: stage.id, name: stage.name } : null,
    applied: APPLY,
    months: monthResults
  };
}

async function createValuesForDataset(dataset) {
  const orgUnit = pickOrgUnit(dataset.organisationUnits);
  const monthResults = [];
  const maxOpenPeriod = "2026-02";

  for (const month of MONTHS) {
    if (month.label > maxOpenPeriod && !FORCE) {
      monthResults.push({
        month: month.label,
        orgUnit: { id: orgUnit.id, name: orgUnit.name },
        skipped: true,
        reason: `Dataset period blocked by latest open future period ${maxOpenPeriod.replace("-", "")}`
      });
      continue;
    }

    const existingValueCount = await datasetHasValues(dataset.id, orgUnit.id, month.label);
    const expectedValueCount = (dataset.dataSetElements || []).length;
    if (existingValueCount >= expectedValueCount && !FORCE) {
      monthResults.push({
        month: month.label,
        orgUnit: { id: orgUnit.id, name: orgUnit.name },
        skipped: true,
        reason: `Existing dataValueSets count ${existingValueCount} already meets or exceeds expected ${expectedValueCount}`
      });
      continue;
    }

    const dataValues = buildDatasetValues(dataset, month.label);
    const payload = {
      dataSet: dataset.id,
      completeDate: new Date().toISOString().slice(0, 10),
      period: month.label,
      orgUnit: orgUnit.id,
      dataValues
    };

    let responseBody = null;
    if (APPLY) {
      responseBody = await api("dataValueSets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    }

    monthResults.push({
      month: month.label,
      orgUnit: { id: orgUnit.id, name: orgUnit.name },
      skipped: false,
      valueCount: dataValues.length,
      sampleValues: dataValues.slice(0, 5),
      importSummary: responseBody
    });
  }

  return {
    type: "dataset",
    id: dataset.id,
    name: dataset.name,
    orgUnit,
    applied: APPLY,
    months: monthResults
  };
}

async function main() {
  const report = {
    generatedAt: new Date().toISOString(),
    mode: APPLY ? "apply" : "dry-run",
    force: FORCE,
    trackerExcluded: TRACKER_PROGRAM_ID,
    results: []
  };

  for (const programId of PROGRAM_IDS) {
    if (programId === TRACKER_PROGRAM_ID) {
      continue;
    }
    const program = await fetchProgram(programId);
    report.results.push(await createEventsForProgram(program));
  }

  for (const datasetId of DATASET_IDS) {
    const dataset = await fetchDataset(datasetId);
    report.results.push(await createValuesForDataset(dataset));
  }

  fs.mkdirSync(OUT_DIR, { recursive: true });
  const reportPath = path.join(
    OUT_DIR,
    `q1_non_tracker_dummy_data_${APPLY ? "apply" : "dry_run"}_${utcStamp()}.json`
  );
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ reportPath, mode: report.mode }, null, 2));
}

main().catch((error) => {
  const details = {
    message: error.message,
    status: error.status,
    body: error.body
  };
  console.error(JSON.stringify(details, null, 2));
  process.exit(1);
});
