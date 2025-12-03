
# 🏫 School Site Selection – PostGIS + QGIS + LLM SQL Assistant

## 📌 1. Objective  
Find new suitable areas for building a new school in the study area using geospatial criteria.

---

## 📌 2. Selection Criteria  
A land parcel must satisfy:

1. **Land use type**:  
   - Un-Used  
   - Commercial Lands  
   - Agricultural Areas  

2. **Area ≥ 5000 m²**

3. **No buildings on the parcel**

4. **Within 25 meters of nearest road**

---

## 📌 3. Final SQL Query  
```sql
SELECT 
    l.id,
    l.geom
FROM 
    "Landuse" l
WHERE 
    l."TYPE" IN ('Un-Used', 'Commercial Lands', 'Agricultural Areas')
AND 
    l."AREA" >= 5000
AND NOT EXISTS (
    SELECT 1
    FROM "Buildings" b
    WHERE ST_Intersects(b.geom, l.geom)
)
AND EXISTS (
    SELECT 1
    FROM "Roads" r
    WHERE ST_DWithin(l.geom, r.geom, 25)
);
```

---

## 📌 4. QGIS Loading Procedure

1. Open **DB Manager**  
2. Select database → **SQL Window**  
3. Paste SQL  
4. Click **Execute**  
5. Press **Load as new layer**  
6. Choose:  
   - Unique column → `id`  
   - Geometry column → `geom`  
7. Click **Load**

If the layer doesn’t appear:  
Right-click → **Set Layer CRS** → Match CRS of `Landuse`.

---

## 📌 5. Chatbot Behavior (LLM SQL Assistant)

### ✔ Fixed school-site SQL override  
Whenever user requests school site selection, chatbot must return *exact SQL above*.

---

## 📌 6. Run Instructions (Plugin Workflow)

### Step 1 — Connect to Database
Fill in:  
- Host, Port, DB Name, User, Password  
Click **Connect**

### Step 2 — Ask Chatbot  
Write:  
```
Find new areas suitable for building a new school.
```  
Click **Generate SQL**

### Step 3 — Copy SQL  
Paste it manually into QGIS DB Manager.

### Step 4 — Load Layer  
Use **Load as new layer** settings.

---

## 📌 7. Result  
Final output: **7 suitable parcels** for new school construction.

---
