sap.ui.define([
    "sap/ui/base/Object",
    "sap/ui/model/json/JSONModel",
], function (BaseObject, JSONModel) {
    "use strict";

    return BaseObject.extend("findloc.findloc.controller.LocationService", {

        fetchLocation: async function (sEngine, sQuery, sModelName) {
            if (typeof sEngine !== "string" || !["SAP", "OS"].includes(sEngine)) {
                throw new TypeError("Invalid argument: 'sEngine' must be 'SAP' or 'OPENSEARCH'");
            }
            if (typeof sQuery !== "string" || !sQuery.trim()) {
                throw new TypeError("Invalid argument: 'sQuery' must be a non-empty string");
            }
            this.sMcpEndpoint = "https://sap-mcp-server-hilarious-vicuna-jf.cfapps.us10-001.hana.ondemand.com/test/smart-query";
            // Route to appropriate endpoint on Python BTP Backend
            var oPayload = {
                prompt: sQuery.trim(),
                model: sModelName,
                sap_os: sEngine
            };
            var oResponse = await this._callMcpServer(this.sMcpEndpoint, oPayload);
            return this._parseAndValidateResponse(sEngine, oResponse);
            
        },

        /**
         * Normalizes heterogeneous response payloads into map-ready locations
         */
        _parseAndValidateResponse: function (sEngine, oData) {
            const aLocations = [];
            const sMessage = {};

            if (sEngine === "SAP") {
                // Expecting { latitude: number, longitude: number, location_name: string }
                const nLat = parseFloat(oData.sap_raw_data?.Lattd);
                const nLng = parseFloat(oData.sap_raw_data?.Lngtd);
                const sKey = oData.sap_raw_data?.Iso2c + "_" + oData.sap_raw_data?.Locid;
                if (this._isValidCoordinate(nLat, nLng)) {
                    aLocations.push({
                        latitude: nLat,
                        longitude: nLng,
                        label: oData.location_name || "SAP Location",
                        key: sKey,
                    });
                }
            } else {
                // OpenSearch middleware / Smart Query parser
                const aHits = oData.sap_raw_data?.hits;

                if (aHits == undefined){
                    sMessage = { inforamtion : oData.ai_response };
                    return;
                }

                aHits.forEach(function (oItem) {
                    const oSource = oItem._source || oItem;
                    const nLat = parseFloat(oSource.latitude || oSource.lat || oSource.Lattd);
                    const nLng = parseFloat(oSource.longitude || oSource.lon || oSource.Lngtd);
                    const sLabel = oSource.Altnm || oSource.Locnm || oSource.display_name || "Location Pin";
                    const sKey = oItem.Iso2c + "_" + oItem.Locid;

                    if (this._isValidCoordinate(nLat, nLng)) {
                        aLocations.push({
                            latitude: nLat,
                            longitude: nLng,
                            label: sLabel,
                            key: sKey,
                        });
                    }
                }.bind(this));
            }

            if (aLocations.length === 0) {
                throw new Error("No valid coordinates found for the requested query.");
            }
            return aLocations;
        },
        _isValidCoordinate: function (nLat, nLng) {
            return !Number.isNaN(nLat) &&
                !Number.isNaN(nLng) &&
                nLat >= -90 && nLat <= 90 &&
                nLng >= -180 && nLng <= 180;
        },
        _callMcpServer: function (sUrl, oPayload) {
            return new Promise(function (resolve, reject) {
                $.ajax({
                    url: sUrl,
                    type: "POST",
                    contentType: "application/json",
                    data: JSON.stringify(oPayload),
                    dataType: "json",
                    timeout: 600000, // 600s timeout for LLM generation
                    success: function (data) {
                        resolve(data);
                    },
                    error: function (jqXHR, textStatus, errorThrown) {
                        reject({
                            status: jqXHR.status,
                            statusText: textStatus,
                            responseText: jqXHR.responseText,
                            error: errorThrown
                        });
                    }
                });
            });
        },

    });
});