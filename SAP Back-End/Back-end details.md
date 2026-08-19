# SAP ABAP Geographic Data Management Framework

## Overview

This document provides technical documentation for the Geographic Data Management Framework implemented via `ZCL_GEO_CORE` (Core Business & Data Access Handler) and `ZCL_ZGEO_DPC_EXT` (OData Data Provider Class Extension).

The framework handles geographical information including countries, regions, flags, currencies, and neighboring country relationships via SAP Gateway OData Services.

---

## Database Schema (Transparent Tables)

### 1. `ZGEO_COUNTTTRY` - Country Master Data

Stores master details for countries.

![alt text](image.png)
---

### 2. `ZGEO_COUNTTTRY_T` - Country Names (Text Table)

Stores localized text descriptions for country codes.

![alt text](image-1.png)

---

### 3. `ZGEO_CNTRY_DTAIL` - Regional & Detailed Location Data

Stores granular location details like states, regions, or cities linked to a country.

![alt text](image-2.png)

---

## Core Classes Architecture

### 1. `ZCL_GEO_CORE` - Business Logic Layer

#### Public Types Definition
```abap
BEGIN OF ty_name,
    spras TYPE spras,
    iso2c TYPE zgeo_iso2c,
    dscrp TYPE zgeo_dscrp,
END OF ty_name.

BEGIN OF ty_flag,
    cntry TYPE zgeo_iso2c,
    cnflg TYPE zgeo_cnflg,
END OF ty_flag.

BEGIN OF ty_neighbour,
    cntry TYPE char2,
    ngbrs TYPE char2,
END OF ty_neighbour.

BEGIN OF ty_country_deep,
    iso2c               TYPE char2,
    dscrp               TYPE string,
    iso3c               TYPE char3,
    isonm               TYPE char3,
    phncd               TYPE char10,
    cpitl               TYPE string,
    cntnt               TYPE string,
    lattd               TYPE string,
    lngtd               TYPE string,
    arask               TYPE string,
    waers               TYPE waers,
    cnflg               TYPE string,
    txtdr               TYPE zgeo_txtdr,
    locle               TYPE zgeo_locle,
    countrtoname        TYPE ty_name,      " 1:1 Navigation
    countrytoflag       TYPE ty_flag,      " 1:1 Navigation
    countrytoneighbours TYPE STANDARD TABLE OF ty_neighbour WITH DEFAULT KEY, " 1:N Navigation
    countrytoregion     TYPE zgeo_cntry_dtail_t,
END OF ty_country_deep.
```

#### Class Methods

| Method | Type | Description | Key Inputs | Output |
| :--- | :--- | :--- | :--- | :--- |
| `INSERT_COUNTRY` | Instance Public | Persists deep country entity payload across master & text tables. | `IO_DATA` (`/IWBEP/IF_MGW_ENTRY_PROVIDER`) | `RS_DATA` (`TY_COUNTRY_DEEP`) |
| `GET_COUNTRY_ALL_DETAILS` | Instance Public | Fetches complete deep country structure including flags, neighbours, and regions. | `IV_ISO2C` (`ZGEO_ISO2C`) | `RS_DETAISL` (`TY_COUNTRY_DEEP`) |
| `GET_COUNTRY_FLAG` | Instance Public | Gets flag data for a specific country ISO code. | `IV_ISO2C` (`ZGEO_ISO2C`) | `RS_FLAG` (`ZGEO_CNTRY_FLAG`) |
| `GET_REGION_DETAILS` | Instance Public | Retrieves single region details by location name. | `IV_LOCNM` (`ZGEO_LOCNM`) | `RS_REGION` (`ZGEO_CNTRY_DTAIL`) |
| `GET_REGION_DETAILS_ALL` | Instance Public | Retrieves all regions for a given country code. | `IV_ISO2C` (`ZGEO_ISO2C`) | `RT_REGION` (`ZGEO_CNTRY_DTAIL_T`) |
| `GET_LOCATION_DETAILS` | Instance Public | Resolves location details by location name search. | `IV_LOCNM` (`ZGEO_LOCNM`) | `RS_LOCATION` (`ZGEO_LOCATION_S`) |
| `GET_LOCATIONS_DETAILS` | Instance Public | Retrieves detailed location record by ISO2C and Location ID. | `IV_ISO2C`, `IV_LOCID` | `RS_LOCATIONS` (`ZGEO_LOCATION_S`) |
| `GET_DOMAIN_TEXT` | Instance Public | Fetches domain fixed value texts using function `DD_DOMVALUES_GET`. | `IV_DOMNAME` (`DOMNAME`) | `RT_TEXT` (`DD07V_T`) |
| `GET_CURRENCY_TEXT` | Instance Public | Fetches localized currency description from `TCURT`. | `IV_WAERS` (`WAERS`) | `RV_CURNM` (`ZGEO_CURR_NM`) |
| `GET_ALL_COUNTRY` | Instance Public | Retrieves full list of all countries mapped with localized names and continent labels. | None | `RT_LOCATION` (`ZGEO_LOCATION_T`) |

---

### 2. `ZCL_ZGEO_DPC_EXT` - OData Service Implementation Layer

Inherits from `ZCL_ZGEO_DPC` to expose OData endpoints.

#### Implemented Methods

| Method | Scope | Trigger / EntitySet | Description |
| :--- | :--- | :--- | :--- |
| `/IWBEP/IF_MGW_APPL_SRV_RUNTIME~CREATE_DEEP_ENTITY` | Public Redefinition | `countrySet` | Handles deep insert OData payloads for creating country master data alongside nested entities (names, flags, neighbours, regions). |
| `LOCATIONSET_GET_ENTITY` | Protected Redefinition | `LocationSet` | Resolves single entity key `Locnm` and delegates data retrieval to `ZCL_GEO_CORE->GET_LOCATION_DETAILS`. |
| `LOCATIONSET_GET_ENTITYSET` | Protected Redefinition | `LocationSet` | Supports entity set queries based on filter parameters (`ISO2C` + `LOCID` or `LOCNM`). Defaults to retrieving all countries if no filters are applied. |
| `REGIONSET_GET_ENTITYSET` | Protected Redefinition | `RegionSet` | Filters and retrieves all regional structures matching the provided `ISO2C` country key. |

---

## OData Endpoint Integration Flow

```
[ Client / OData Consumer ]
           │
           ▼
[ ZCL_ZGEO_DPC_EXT ]  (Gateway Runtime)
           │
           ├──► CREATE_DEEP_ENTITY ('countrySet')  ──► ZCL_GEO_CORE->INSERT_COUNTRY()
           ├──► LOCATIONSET_GET_ENTITY             ──► ZCL_GEO_CORE->GET_LOCATION_DETAILS()
           ├──► LOCATIONSET_GET_ENTITYSET          ──► ZCL_GEO_CORE->GET_ALL_COUNTRY() / GET_LOCATIONS_DETAILS()
           └──► REGIONSET_GET_ENTITYSET            ──► ZCL_GEO_CORE->GET_REGION_DETAILS_ALL()
```