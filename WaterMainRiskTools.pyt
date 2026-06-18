# -*- coding: utf-8 -*-
"""
WaterMainRiskTools.pyt
Python toolbox for computing a simple water main risk score in ArcGIS Pro.

Tool: Compute Simple Risk (Age & Diameter)
- Input:  water mains feature class with INSTALL_YR, OUTSD_DMTR, DEPTH
- Output: adds PIPE_AGE, DIAMETER_MM, DEPTH_M, SIMPLE_RISK, RISK_RANK, TOP1PCT fields
"""

import arcpy
import datetime
import math


class WaterMainRiskTools(object):
    """Toolbox container."""

    def __init__(self):
        self.label = "Water Main Risk Tools"
        self.alias = "wmrisk"
        self.tools = [ComputeSimpleRisk]


class ComputeSimpleRisk(object):
    """Compute a simple age + diameter based risk score."""

    def __init__(self):
        self.label = "Compute Simple Risk (Age & Diameter)"
        self.description = (
            "Uses installation year and pipe diameter to compute a simple risk score, "
            "rankings, and a Top 1%% flag for water main segments."
        )
        self.canRunInBackground = False

    def getParameterInfo(self):
        """Define parameters for the tool."""

        in_fc = arcpy.Parameter(
            displayName="Input water main feature class",
            name="in_fc",
            datatype="DEFeatureClass",
            parameterType="Required",
            direction="Input"
        )

        install_field = arcpy.Parameter(
            displayName="Installation year field",
            name="install_field",
            datatype="Field",
            parameterType="Required",
            direction="Input"
        )
        install_field.parameterDependencies = [in_fc.name]
        install_field.value = "INSTALL_YR"

        diam_field = arcpy.Parameter(
            displayName="Outside diameter field (usually inches)",
            name="diam_field",
            datatype="Field",
            parameterType="Required",
            direction="Input"
        )
        diam_field.parameterDependencies = [in_fc.name]
        diam_field.value = "OUTSD_DMTR"

        depth_field = arcpy.Parameter(
            displayName="Depth field (feet, optional)",
            name="depth_field",
            datatype="Field",
            parameterType="Optional",
            direction="Input"
        )
        depth_field.parameterDependencies = [in_fc.name]
        depth_field.value = "DEPTH"

        return [in_fc, install_field, diam_field, depth_field]

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        return

    def updateMessages(self, parameters):
        return

    def execute(self, parameters, messages):
        """Main logic: compute age, simple risk, rank, and Top 1%% flag."""

        in_fc = parameters[0].valueAsText
        install_field = parameters[1].valueAsText
        diam_field = parameters[2].valueAsText
        depth_field = parameters[3].valueAsText if parameters[3].valueAsText else None

        messages.addMessage(f"Input FC: {in_fc}")
        messages.addMessage(f"Installation year field: {install_field}")
        messages.addMessage(f"Diameter field: {diam_field}")
        if depth_field:
            messages.addMessage(f"Depth field: {depth_field}")

        # Get OID field for ranking
        oid_field = arcpy.Describe(in_fc).OIDFieldName

        # ------------------------------------------------------------------ #
        # 1. Ensure output fields exist
        # ------------------------------------------------------------------ #
        def ensure_field(name, ftype):
            existing = [f.name.upper() for f in arcpy.ListFields(in_fc)]
            if name.upper() not in existing:
                arcpy.AddField_management(in_fc, name, ftype)
                messages.addMessage(f"Added field {name}")

        ensure_field("PIPE_AGE", "LONG")
        ensure_field("DIAMETER_MM", "DOUBLE")
        if depth_field:
            ensure_field("DEPTH_M", "DOUBLE")
        ensure_field("SIMPLE_RISK", "DOUBLE")
        ensure_field("RISK_RANK", "LONG")
        ensure_field("TOP1PCT", "SHORT")

        # ------------------------------------------------------------------ #
        # 2. Compute age, diameter_mm, depth_m, simple risk
        # ------------------------------------------------------------------ #
        current_year = datetime.datetime.now().year
        messages.addMessage(f"Using current year = {current_year} for age calculation.")

        # First pass: compute features and store [oid, risk] for later ranking
        risk_list = []

        fields = [oid_field, install_field, diam_field]
        if depth_field:
            fields.append(depth_field)
        fields += ["PIPE_AGE", "DIAMETER_MM"]
        if depth_field:
            fields.append("DEPTH_M")
        fields.append("SIMPLE_RISK")

        with arcpy.da.UpdateCursor(in_fc, fields) as cur:
            for row in cur:
                idx = 0
                oid = row[idx]; idx += 1
                inst_val = row[idx]; idx += 1
                diam_val = row[idx]; idx += 1

                depth_val = None
                if depth_field:
                    depth_val = row[idx]; idx += 1

                # compute pipe age
                try:
                    inst_year = int(inst_val) if inst_val is not None else None
                except Exception:
                    inst_year = None

                if inst_year is None or inst_year <= 0 or inst_year > current_year:
                    pipe_age = None
                else:
                    pipe_age = current_year - inst_year

                # compute diameter in mm (assume inches if reasonable)
                try:
                    diam = float(diam_val) if diam_val is not None else None
                except Exception:
                    diam = None

                if diam is not None:
                    # if looks like inches, convert; else treat as mm
                    if diam < 200:  # 200 inches = 5 meters, more than any pipe
                        diam_mm = diam * 25.4
                    else:
                        diam_mm = diam
                else:
                    diam_mm = None

                # depth in meters
                depth_m = None
                if depth_field and depth_val is not None:
                    try:
                        d_ft = float(depth_val)
                        depth_m = d_ft * 0.3048
                    except Exception:
                        depth_m = None

                # simple risk: older + smaller = higher risk
                # we normalize age and inverse diameter roughly; we will re-scale later
                if pipe_age is not None and diam_mm is not None and diam_mm > 0:
                    # temporary risk; final scaling after cursor
                    tmp_risk = float(pipe_age) / diam_mm
                elif pipe_age is not None:
                    tmp_risk = float(pipe_age)
                else:
                    tmp_risk = 0.0

                # write back
                widx = len(fields) - (4 if depth_field else 3)  # recompute indices
                # Rebuild indices explicitly to avoid confusion
                # [oid, inst, diam, (depth), PIPE_AGE, DIAMETER_MM, (DEPTH_M), SIMPLE_RISK]
                if depth_field:
                    row[4] = pipe_age
                    row[5] = diam_mm
                    row[6] = depth_m
                    row[7] = tmp_risk
                else:
                    row[3] = pipe_age
                    row[4] = diam_mm
                    row[5] = tmp_risk

                cur.updateRow(row)
                risk_list.append((oid, tmp_risk))

        messages.addMessage("Basic feature fields and preliminary risk values computed.")

        # ------------------------------------------------------------------ #
        # 3. Normalize risk, rank, and Top 1%
        # ------------------------------------------------------------------ #
        if not risk_list:
            messages.addWarningMessage("No features were processed; skipping ranking.")
            return

        # Normalize risk to 0–1 for readability
        all_risks = [r for _, r in risk_list]
        max_risk = max(all_risks) if all_risks else 1.0
        if max_risk == 0:
            max_risk = 1.0

        # sort descending by risk
        risk_list_sorted = sorted(risk_list, key=lambda x: x[1], reverse=True)

        # compute ranks and top 1%
        n = len(risk_list_sorted)
        top_cut = max(1, int(n * 0.01))

        rank_map = {}
        prob_map = {}
        top_map = {}

        for rank, (oid, r) in enumerate(risk_list_sorted, start=1):
            rank_map[oid] = rank
            prob_map[oid] = float(r) / max_risk  # 0–1 simple risk
            top_map[oid] = 1 if rank <= top_cut else 0

        messages.addMessage(f"Total segments: {n}")
        messages.addMessage(f"Top 1% threshold: {top_cut} segments")

        # write rank, normalized risk, and top1pct
        with arcpy.da.UpdateCursor(in_fc, [oid_field, "SIMPLE_RISK", "RISK_RANK", "TOP1PCT"]) as cur:
            for oid, risk_val, rank_val, top_flag in cur:
                if oid in rank_map:
                    cur.updateRow((
                        oid,
                        prob_map.get(oid, 0.0),
                        rank_map.get(oid, None),
                        top_map.get(oid, 0)
                    ))

        messages.addMessage("Simple risk, rankings, and Top 1% flag written to feature class.")
        messages.addMessage("Fields added/updated: PIPE_AGE, DIAMETER_MM, DEPTH_M, SIMPLE_RISK, RISK_RANK, TOP1PCT.")
