# Data availability

The original archive does not contain raw or intermediate provider-level datasets. Obtain the relevant historical files from:

- [CMS by Provider and Service](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider-and-service) (2024)
- [CMS by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider) (2019–2024)
- [HHS-OIG LEIE](https://oig.hhs.gov/exclusions/exclusions_list.asp) (October 2026 snapshot)

Filter CMS records to Virginia (Rndrng_Prvdr_State_Abrvtn = VA), preserve identifiers as strings locally, and prepare the expected files:

| File | Preparation |
|---|---|
| va_2024_provider_service.csv | Virginia provider-service records |
| va_2024_provider.csv | Virginia provider records |
| va_2019_2023_provider.csv | Concatenate annual Virginia provider records with a year column |
| hcpcs_desc.csv | Unique HCPCS_Cd and HCPCS_Desc fields |
| leie_npi_or_va_2026-10.csv | October 2026 LEIE, records with nonzero NPI or Virginia address |
| national_case_control_sample.psv | Derived from the national browser script |
| national_2019_setting_sample.psv | Historical case-control sample with facility share and directory group size |

The original preparation code for the setting sample is not included. A current LEIE download is not necessarily the historical snapshot. Run scripts from the repository root. Do not redistribute linked individual provider scores.
