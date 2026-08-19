CLASS zcl_geo_core DEFINITION
  PUBLIC
  CREATE PUBLIC.

  PUBLIC SECTION.
    TYPES:
      BEGIN OF ty_name,
        spras TYPE spras,
        iso2c TYPE zgeo_iso2c,
        dscrp TYPE zgeo_dscrp,
      END OF  ty_name.
    TYPES:
      BEGIN OF ty_flag,
        cntry TYPE zgeo_iso2c,
        cnflg TYPE zgeo_cnflg,
      END OF ty_flag.
    TYPES:
      BEGIN OF ty_neighbour,
        cntry TYPE char2,
        ngbrs TYPE char2,
      END OF ty_neighbour.
    TYPES:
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
        countrtoname        TYPE  ty_name, " 1:1 Navigation
        countrytoflag       TYPE  ty_flag,
        countrytoneighbours TYPE STANDARD TABLE OF ty_neighbour " 1:N Navigation (Array)
                    WITH DEFAULT KEY,
        countrytoregion     TYPE zgeo_cntry_dtail_t,
      END OF ty_country_deep.

    METHODS insert_country
      IMPORTING io_data        TYPE REF TO /iwbep/if_mgw_entry_provider
      RETURNING VALUE(rs_data) TYPE ty_country_deep
      RAISING   /iwbep/cx_mgw_busi_exception.

    METHODS get_country_all_details
      IMPORTING iv_iso2c          TYPE zgeo_iso2c
      RETURNING VALUE(rs_detaisl) TYPE ty_country_deep.

    METHODS get_country_flag
      IMPORTING iv_iso2c       TYPE zgeo_iso2c
      RETURNING VALUE(rs_flag) TYPE zgeo_cntry_flag.

    METHODS get_region_details
      IMPORTING iv_locnm         TYPE zgeo_locnm
      RETURNING VALUE(rs_region) TYPE zgeo_cntry_dtail.

    METHODS get_location_details
      IMPORTING iv_locnm           TYPE zgeo_locnm
      RETURNING VALUE(rs_location) TYPE zgeo_location_s.

    METHODS get_domain_text
      IMPORTING iv_domname     TYPE domname
      RETURNING VALUE(rt_text) TYPE dd07v_t.

    METHODS get_currency_text
      IMPORTING iv_waers        TYPE waers
      RETURNING VALUE(rv_curnm) TYPE zgeo_curr_nm.

    METHODS get_all_country
      RETURNING VALUE(rt_location) TYPE zgeo_location_t.

    METHODS get_region_details_all
      IMPORTING iv_iso2c         TYPE zgeo_iso2c
      RETURNING VALUE(rt_region) TYPE zgeo_cntry_dtail_t.

    METHODS get_locations_details
      IMPORTING iv_iso2c            TYPE zgeo_iso2c
                iv_locid            TYPE zgeo_locid
      RETURNING VALUE(rs_locations) TYPE zgeo_location_s.

  PROTECTED SECTION.

  PRIVATE SECTION.
ENDCLASS.


CLASS zcl_geo_core IMPLEMENTATION.
* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_ALL_COUNTRY
* +-------------------------------------------------------------------------------------------------+
* | [<-()] RT_LOCATION                    TYPE        ZGEO_LOCATION_T
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_all_country.
    DATA(lt_text) = get_domain_text( 'ZGEO_CNTNT' ).
    SELECT * FROM zgeo_counttry
      INTO TABLE @DATA(lt_country).

    SELECT * FROM zgeo_counttry_t
      INTO TABLE @DATA(lt_country_t).
    LOOP AT lt_country INTO DATA(ls_country).
      SELECT * FROM zgeo_cntry_dtail
        WHERE iso2c = @ls_country-iso2c
                " TODO: variable is assigned but never used (ABAP cleaner)
        INTO @DATA(ls_region)
        UP TO 1 ROWS.
      ENDSELECT.
      DATA(ls_cnt_nam) = lt_country_t[ iso2c = ls_country-iso2c ].
      APPEND VALUE #( iso2c = ls_country-iso2c
                      iso3c = ls_country-iso3c
                      txtdr = ls_country-txtdr
                      phncd = ls_country-phncd
                      locle = ls_country-locle
                      cntnt = ls_country-cntnt
                      dscrp = ls_cnt_nam-dscrp
                      cntnm = VALUE #( lt_text[ domvalue_l = ls_country-cntnt ]-ddtext OPTIONAL )
                      locty = 'Country'
                      locnm = ls_cnt_nam-dscrp
                      ascin = ls_cnt_nam-dscrp
                      cpitl = ls_country-cpitl
                      arask = ls_country-arask
                      waers = ls_country-waers
                      curnm = get_currency_text( ls_country-waers )
                      altnm = ls_cnt_nam-dscrp
                      lattd = ls_country-lattd
                      lngtd = ls_country-lngtd
                      cnflg = '' )
             TO rt_location.
    ENDLOOP.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_COUNTRY_ALL_DETAILS
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ISO2C                       TYPE        ZGEO_ISO2C
* | [<-()] RS_DETAISL                     TYPE        TY_COUNTRY_DEEP
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_country_all_details.
    SELECT * FROM zgeo_counttry
      WHERE iso2c = @iv_iso2c
      INTO @DATA(ls_country)
      UP TO 1 ROWS.
    ENDSELECT.
    IF sy-subrc <> 0.
      RETURN.
    ENDIF.

    MOVE-CORRESPONDING ls_country TO rs_detaisl.
    SELECT * FROM zgeo_counttry_t
      WHERE spras = @sy-langu
        AND iso2c = @iv_iso2c
      INTO CORRESPONDING FIELDS OF @rs_detaisl-countrtoname
      UP TO 1 ROWS.
    ENDSELECT.
    SELECT * FROM zgeo_cntry_flag
      WHERE cntry = @iv_iso2c
      INTO CORRESPONDING FIELDS OF @rs_detaisl-countrytoflag
      UP TO 1 ROWS.
    ENDSELECT.

    SELECT * FROM zgeo_cntry_nbrs
      WHERE cntry = @iv_iso2c
      INTO CORRESPONDING FIELDS OF TABLE @rs_detaisl-countrytoneighbours.

    SELECT * FROM zgeo_cntry_dtail
      WHERE iso2c = @iv_iso2c
      INTO CORRESPONDING FIELDS OF TABLE @rs_detaisl-countrytoregion.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_COUNTRY_FLAG
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ISO2C                       TYPE        ZGEO_ISO2C
* | [<-()] RS_FLAG                        TYPE        ZGEO_CNTRY_FLAG
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_country_flag.
    SELECT * FROM zgeo_cntry_flag
      WHERE cntry = @iv_iso2c
      INTO @rs_flag
      UP TO 1 ROWS.
    ENDSELECT.
    IF sy-subrc = 0.
      RETURN.
    ENDIF.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_CURRENCY_TEXT
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_WAERS                       TYPE        WAERS
* | [<-()] RV_CURNM                       TYPE        ZGEO_CURR_NM
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_currency_text.
    SELECT SINGLE ltext FROM tcurt
      INTO @rv_curnm
      WHERE spras = @sy-langu
        AND waers = @iv_waers.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_DOMAIN_TEXT
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_DOMNAME                     TYPE        DOMNAME
* | [<-()] RT_TEXT                        TYPE        DD07V_T
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_domain_text.
    " TODO: variable is assigned but never used (ABAP cleaner)
    DATA return_code TYPE i.

    CALL FUNCTION 'DD_DOMVALUES_GET'
      EXPORTING  domname        = iv_domname
                 text           = abap_true
      IMPORTING  rc             = return_code
      TABLES     dd07v_tab      = rt_text
      EXCEPTIONS wrong_textflag = 1
                 OTHERS         = 2.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_LOCATIONS_DETAILS
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ISO2C                       TYPE        ZGEO_ISO2C
* | [--->] IV_LOCID                       TYPE        ZGEO_LOCID
* | [<-()] RS_LOCATIONS                   TYPE        ZGEO_LOCATION_S
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_locations_details.
    SELECT SINGLE * FROM zgeo_cntry_dtail
      INTO @DATA(ls_details)
      WHERE iso2c = @iv_iso2c
        AND locid = @iv_locid.
    SELECT SINGLE * FROM zgeo_counttry_t
      INTO @DATA(ls_country_t)
      WHERE iso2c = @iv_iso2c.
    SELECT * FROM zgeo_counttry
      WHERE iso2c = @iv_iso2c
      INTO @DATA(ls_country)
      UP TO 1 ROWS.
    ENDSELECT.
    IF ls_country IS INITIAL.
      RETURN.
    ENDIF.

    DATA(lt_text) = get_domain_text( 'ZGEO_CNTNT' ).
    rs_locations = VALUE #( iso2c = ls_country-iso2c
                            iso3c = ls_country-iso3c
                            txtdr = ls_country-txtdr
                            phncd = ls_country-phncd
                            locle = ls_country-locle
                            cntnt = ls_country-cntnt
                            dscrp = ls_country_t-dscrp
                            cntnm = VALUE #( lt_text[ domvalue_l = ls_country-cntnt ]-ddtext OPTIONAL )
                            locty = ls_details-locty
                            locnm = ls_details-locnm
                            ascin = ls_details-ascin
                            cpitl = ls_country-cpitl
                            arask = ls_country-arask
                            waers = ls_country-waers
                            curnm = get_currency_text( ls_country-waers )
                            altnm = ls_details-altnm
                            lattd = ls_details-lattd
                            lngtd = ls_details-lngtd
                            cnflg = get_country_flag( ls_country-iso2c )-cnflg ).
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_LOCATION_DETAILS
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_LOCNM                       TYPE        ZGEO_LOCNM
* | [<-()] RS_LOCATION                    TYPE        ZGEO_LOCATION_S
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_location_details.
    DATA lt_r_dscrp TYPE RANGE OF zgeo_dscrp.

    IF iv_locnm IS NOT INITIAL.
      lt_r_dscrp = VALUE #( ( sign = 'I' option = 'CP' low = |*{ iv_locnm }*| ) ).
    ENDIF.
    SELECT SINGLE * FROM zgeo_counttry_t
      INTO @DATA(ls_country)
      WHERE dscrp IN @lt_r_dscrp.
    IF sy-subrc = 0.
      DATA(lv_dscrp) = iv_locnm.
      SELECT * FROM zgeo_counttry
        WHERE iso2c = @ls_country-iso2c
        INTO @DATA(ls_details)
        UP TO 1 ROWS.
      ENDSELECT.
      DATA(lv_lattd) = ls_details-lattd.
      DATA(lv_lngtd) = ls_details-lngtd.
      SELECT * FROM zgeo_cntry_dtail
        WHERE iso2c = @ls_country-iso2c
        INTO @DATA(ls_region)
        UP TO 1 ROWS.
      ENDSELECT.
    ELSE.
      SELECT SINGLE * FROM zgeo_cntry_dtail
        WHERE locnm = @iv_locnm
        INTO @ls_region.
      IF sy-subrc = 0.
        lv_lattd = ls_region-lattd.
        lv_lngtd = ls_region-lngtd.
        SELECT * FROM zgeo_counttry
          WHERE iso2c = @ls_region-iso2c
          INTO @ls_details
          UP TO 1 ROWS.
        ENDSELECT.
        SELECT * FROM zgeo_counttry_t
          WHERE iso2c = @ls_region-iso2c
          INTO @ls_country
          UP TO 1 ROWS.
        ENDSELECT.
        lv_dscrp = ls_country-dscrp.
      ENDIF.
    ENDIF.
    IF ls_country IS NOT INITIAL.
      DATA(lt_text) = get_domain_text( 'ZGEO_CNTNT' ).
      rs_location = VALUE #( iso2c = ls_country-iso2c
                             iso3c = ls_details-iso3c
                             txtdr = ls_details-txtdr
                             phncd = ls_details-phncd
                             locle = ls_details-locle
                             cntnt = ls_details-cntnt
                             dscrp = lv_dscrp
                             cntnm = VALUE #( lt_text[ domvalue_l = ls_details-cntnt ]-ddtext OPTIONAL )
                             locty = ls_region-locty
                             locnm = iv_locnm
                             ascin = ls_region-ascin
                             cpitl = ls_details-cpitl
                             arask = ls_details-arask
                             waers = ls_details-waers
                             curnm = get_currency_text( ls_details-waers )
                             altnm = ls_region-altnm
                             lattd = lv_lattd
                             lngtd = lv_lngtd
                             cnflg = get_country_flag( ls_country-iso2c )-cnflg
                             Locid = ls_region-Locid ).
    ENDIF.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_REGION_DETAILS
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_LOCNM                       TYPE        ZGEO_LOCNM
* | [<-()] RS_REGION                      TYPE        ZGEO_CNTRY_DTAIL
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_region_details.
    SELECT SINGLE * FROM zgeo_cntry_dtail
      INTO @rs_region
      WHERE locnm = @iv_locnm.
    IF sy-subrc = 0.
      RETURN.
    ENDIF.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->GET_REGION_DETAILS_ALL
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ISO2C                       TYPE        ZGEO_ISO2C
* | [<-()] RT_REGION                      TYPE        ZGEO_CNTRY_DTAIL_T
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD get_region_details_all.
    SELECT * FROM zgeo_cntry_dtail
      WHERE iso2c = @iv_iso2c
      INTO TABLE @rt_region.
    IF sy-subrc = 0.
      RETURN.
    ENDIF.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_GEO_CORE->INSERT_COUNTRY
* +-------------------------------------------------------------------------------------------------+
* | [--->] IO_DATA                        TYPE REF TO /IWBEP/IF_MGW_ENTRY_PROVIDER
* | [<-()] RS_DATA                        TYPE        TY_COUNTRY_DEEP
* | [!CX!] /IWBEP/CX_MGW_BUSI_EXCEPTION
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD insert_country.
    DATA ls_deep_payload TYPE ty_country_deep.
    DATA ls_country      TYPE zgeo_counttry.
    DATA ls_country_t    TYPE zgeo_counttry_t.
    DATA ls_flag         TYPE zgeo_cntry_flag.
    DATA lt_neighbour    TYPE zgeo_cntry_nbrs_t.

    TRY.
        io_data->read_entry_data( IMPORTING es_data = ls_deep_payload ).
      CATCH /iwbep/cx_mgw_tech_exception INTO DATA(lx_tech). " TODO: variable is assigned but never used (ABAP cleaner)
        RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                          message = 'Failed to read deep entity payload.' ).
    ENDTRY.

    IF ls_deep_payload-countrytoregion IS NOT INITIAL.
      MODIFY zgeo_cntry_dtail FROM TABLE ls_deep_payload-countrytoregion.
      rs_data = ls_deep_payload.
      RETURN.
    ENDIF.

    ls_country = VALUE #( iso2c = ls_deep_payload-iso2c
                          iso3c = ls_deep_payload-iso3c
                          isonm = ls_deep_payload-isonm
                          phncd = ls_deep_payload-phncd
                          txtdr = ls_deep_payload-txtdr
                          locle = ls_deep_payload-locle
                          cpitl = ls_deep_payload-cpitl
                          cntnt = ls_deep_payload-cntnt
                          arask = ls_deep_payload-arask
                          waers = ls_deep_payload-waers
                          lattd = ls_deep_payload-lattd
                          lngtd = ls_deep_payload-lngtd ).

    ls_country_t = VALUE #( spras = 'E'
                            iso2c = ls_deep_payload-iso2c
                            dscrp = ls_deep_payload-countrtoname-dscrp ).

    ls_flag = VALUE #( cntry = ls_deep_payload-iso2c
                       cnflg = ls_deep_payload-countrytoflag-cnflg ).

    LOOP AT ls_deep_payload-countrytoneighbours INTO DATA(ls_neigh).
      APPEND VALUE #( cntry = ls_deep_payload-iso2c
                      ngbrs = ls_neigh-ngbrs ) TO lt_neighbour.
    ENDLOOP.

    MODIFY : zgeo_cntry_nbrs FROM TABLE lt_neighbour,
zgeo_cntry_flag FROM ls_flag,
zgeo_counttry_t FROM ls_country_t,
zgeo_counttry FROM ls_country.

    rs_data = ls_deep_payload.
  ENDMETHOD.
ENDCLASS.
