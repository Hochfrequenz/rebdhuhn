"""
This module contains models that represent the data from the edi@energy documents.
The central class in this module is the EbdTable.
An EbdTable is the EDI@Energy raw representation of an "Entscheidungsbaum".
"""

import re
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from typing import Annotated

from efoli import EdifactFormatVersion
from pydantic import BaseModel, ConfigDict, Field, model_validator


def _get_package_version(package_name: str) -> str | None:
    """
    Get the version of an installed package, prefixed with 'v'.
    Returns None if the package is not installed.
    """
    try:
        return f"v{version(package_name)}"
    except PackageNotFoundError:
        return None


#: regex used to validate semantic versions with 'v' prefix, e.g. 'v0.18.2' or 'v1.2.3.dev1+g123abc'
SEMANTIC_VERSION_REGEX = r"^v\d+\.\d+\.\d+.*$"

#: Annotated type for semantic versions
SemanticVersion = Annotated[str, Field(pattern=SEMANTIC_VERSION_REGEX)]

#: regex used to validate step numbers, e.g. '4' or '7*'
STEP_NUMBER_REGEX = r"^\d+\*?$"

#: regex used to validate result codes, e.g. 'A01', 'A**', 'AA1'
RESULT_CODE_REGEX = r"^((?:[A-Z]\d+)|(?:A\*{2})|(?:A[A-Z]\d))$"

#: regex used to detect EBD cross-references in notes, e.g. 'EBD E_0621'
EBD_REFERENCE_REGEX = r"EBD (E_\d{4})"

#: regex used to validate EBD codes, e.g. 'E_0621'
_EBD_CODE_REGEX = r"^E_\d{4}$"

#: Annotated type for step numbers
StepNumber = Annotated[str, Field(pattern=STEP_NUMBER_REGEX)]

#: Annotated type for result codes
ResultCode = Annotated[str, Field(pattern=RESULT_CODE_REGEX)]

#: Annotated type for subsequent step numbers (includes 'Ende')
SubsequentStepNumber = Annotated[str, Field(pattern=r"^(?:\d+\*?)|(Ende)$")]

#: Annotated type for EBD codes (e.g., 'E_0621')
EbdCode = Annotated[str, Field(pattern=_EBD_CODE_REGEX)]

#: regex used to validate Pruefidentifikatoren, e.g. '11039'
_PRUEFI_REGEX = r"^\d{5}$"

#: Annotated type for Pruefidentifikatoren (5-digit numeric string)
Pruefidentifikator = Annotated[str, Field(pattern=_PRUEFI_REGEX)]


class EbdPruefidentifikator(BaseModel):
    """
    A Pruefidentifikator paired with its Edifact format version,
    allowing generation of links to ahb-tabellen.hochfrequenz.app.
    """

    model_config = ConfigDict(extra="forbid")

    format_version: EdifactFormatVersion
    pruefidentifikator: Pruefidentifikator


class EbdDocumentReleaseInformation(BaseModel):
    """
    Contains information from the title (first) page of the EDI@Energy document which contains all EBDs.
    """

    model_config = ConfigDict(extra="forbid")

    version: str
    """
    the version of the .docx document/file on which this EBD table is based.
    E.g. '4.0b', because (proper) semantic versioning is for loosers ;)
    """
    release_date: date | None = None
    """
    date on which the .docx document/file was released.
    This corresponds to the 'Stand' field in the EDI@Energy document title page, e.g. '2025-06-23'.
    It might be updated even if the version and original_release_date stay the same to indicate there was a
    'Fehlerkorrektur' in the document.
    """
    # https://imgflip.com/i/a2saev

    original_release_date: date | None = None
    """
    date on which the EBD was originally released; It's called 'Ursprüngliches Publikationsdatum' on the EBD document
    title page. E.g. '2024-10-01'.
    """
    # I think that one could validate that if a `release_date` is set, then the `original_release_date` must be set and
    # before it. But we don't add this validation yet, because we all know the data integrity is... to be improved.

    rebdhuhn_version: SemanticVersion | None = Field(default_factory=lambda: _get_package_version("rebdhuhn"))
    """
    Version of rebdhuhn used to process this EBD, e.g. 'v0.18.2'.
    Automatically populated from the installed package version.
    """

    ebdamame_version: SemanticVersion | None = Field(default_factory=lambda: _get_package_version("ebdamame"))
    """
    Version of ebdamame used to parse this EBD, e.g. 'v0.5.0'.
    Automatically populated from the installed package version.
    """


# pylint:disable=too-few-public-methods, too-many-instance-attributes
class EbdTableMetaData(BaseModel):
    """
    metadata about an EBD table
    """

    model_config = ConfigDict(extra="forbid")

    ebd_code: str
    """
    ID of the EBD; e.g. 'E_0053'
    """
    chapter: str
    """
    Chapter from the EDI@Energy Document
    e.g. MaBiS
    """
    section: str
    """
    Section from the EDI@Energy Document
    e.g. '7.24.1 Datenstatus nach erfolgter Bilanzkreisabrechnung vergeben'
    """
    role: str
    """
    e.g. 'BIKO' for "Prüfende Rolle: 'BIKO'"
    """
    ebd_name: str
    """
    EBD name from the EDI@Energy Document
    e.g. 'E_0003_Bestellung der Aggregationsebene RZ prüfen'
    """
    remark: str | None = None
    """
    remark for empty ebd sections, e.g. 'Derzeit ist für diese Entscheidung kein Entscheidungsbaum notwendig,
    da keine Antwort gegeben wird und ausschließlich die Liste versandt wird.'
    """
    explanation: str | None = None
    """
    plain free text from the EBD's section in the source document (paragraphs one per line, list items prefixed
    with '• ', helper-table rows with cells joined by ' | '), excluding the decision table and code lists.
    None if the section has no text or it was not extracted.
    """

    release_information: EbdDocumentReleaseInformation | None = None
    """
    metadata of the entire EBD document (not the single EBD table)
    """

    note: str | None = None
    """
    Optional note about the source of this EBD table.
    E.g. 'Diese Tabelle stammt aus dem ebd.docx EBD_4.0b_20250606_20250930_20250430'
    """

    link: str | None = None
    """
    Optional link to the source document.
    E.g. 'https://github.com/Hochfrequenz/edi_energy_mirror/blob/.../EBD_4.0b_20250606_....docx'
    """

    pruefidentifikatoren: list[EbdPruefidentifikator] | None = None
    """
    Pruefidentifikatoren associated with this EBD, paired with their format version
    for link generation to ahb-tabellen.hochfrequenz.app.
    None means we didn't check; an empty list means no Pruefidentifikator refers to this EBD.
    """


class EbdCheckResult(BaseModel):
    """
    This describes the result of a Prüfschritt in the EBD.
    The outcome can be either the final leaf of the graph or the key/number of the next Prüfschritt.
    The German column header is 'Prüfergebnis'.

    To model "ja": use result=True, subsequent_step_number=None
    To model "nein🠖2": use result=False, subsequent_step_number="2"
    To model "🠖110": use result=None, subsequent_step_number="110", happens e.g. in E_0594 step_number 105
    """

    model_config = ConfigDict(extra="forbid")

    result: bool | None = None
    """
    Either "ja"=True or "nein"=False
    """

    subsequent_step_number: SubsequentStepNumber | None = None
    """
    Key of the following/subsequent step, e.g. '2', or '6*' or None, if there is no follow up step
    """

    @model_validator(mode="after")
    def validate_only_one_none(self) -> "EbdCheckResult":
        """Validate that result and subsequent_step_number are not both None."""
        if self.result is None and self.subsequent_step_number is None:
            raise ValueError(
                # pylint:disable=line-too-long
                "If the result is not boolean (meaning neither 'ja' nor 'nein' but null), the subsequent step has to be set"  # noqa: E501
            )
        return self


class EbdTableSubRow(BaseModel):
    """
    A sub row describes the outer right 3 columns of a EbdTableRow.
    In most cases there are two sub rows for each TableRow (one for "ja", one for "nein").
    The German column headers are 'Prüfergebnis', 'Code' and 'Hinweis'
    """

    model_config = ConfigDict(extra="forbid")

    check_result: EbdCheckResult
    """
    The column 'Prüfergebnis'
    """
    result_code: ResultCode | None = None
    """
    The outcome if no subsequent step was defined in the CheckResult.
    The German column header is 'Code'.
    """

    note: str | None = None
    """
    An optional note for this outcome.
    E.g. 'Cluster:Ablehnung\nFristüberschreitung'
    The German column header is 'Hinweis'.
    """

    ebd_references: list[EbdCode] = Field(default_factory=list)
    """
    EBD codes referenced in the note field, e.g., ["E_0621"].
    Automatically extracted from note using EBD_REFERENCE_REGEX.
    """

    @model_validator(mode="after")
    def extract_ebd_references(self) -> "EbdTableSubRow":
        """Extract EBD references from note using regex."""
        if self.note:
            self.ebd_references = re.findall(EBD_REFERENCE_REGEX, self.note)
        return self


class EbdTableRow(BaseModel):
    """
    A single row inside the Prüfschritt-Tabelle
    """

    model_config = ConfigDict(extra="forbid")

    step_number: StepNumber
    """
    number of the Prüfschritt, e.g. '1', '2' or '6*'
    The German column header is 'Nr'.
    """
    description: str
    """
    A free text description of the 'Prüfschritt'. It usually ends with a question mark.
    E.g. 'Erfolgt die Aktivierung nach Ablauf der Clearingfrist für die KBKA?'
    The German column header is 'Prüfschritt'.
    """
    sub_rows: list[EbdTableSubRow]
    """
    One table row splits into multiple sub rows: one sub row for each check result (ja/nein)
    """
    use_cases: list[str] | None = None
    """
    If certain rows of the EBD table are only relevant for specific use cases/scenarios, you can denote them here.
    E.g. E_0462 step_number 15 may only be applied for use_cases=["Einzug"].
    and E_0462 step_number 16 is only relevant for use_cases=["Einzug",	"iMS/kME mit RLM"].

    None means, there are no restrictions to when the check from the row shall be performed.
    """

    @model_validator(mode="after")
    def validate_sub_rows(self) -> "EbdTableRow":
        """
        Validate that sub_rows either:
        - Has exactly 2 entries covering both True and False outcomes, OR
        - Has exactly 1 entry with result=None (transition node)
        """
        if len(self.sub_rows) == 2:
            # Check that both True and False occur
            results = {sr.check_result.result for sr in self.sub_rows}
            if results != {True, False}:
                raise ValueError(
                    "Exactly one of the entries in sub_rows has to have check_result.result True and False"
                )
        elif len(self.sub_rows) == 1:
            # Check that it's a transition node (result=None)
            if self.sub_rows[0].check_result.result is not None:
                raise ValueError("The subrow must not have a 'ja' or 'nein' distinction when there is only one subrow")
        else:
            raise ValueError(f"sub_rows must have 1 or 2 entries, got {len(self.sub_rows)}")

        # Validate use_cases if present
        if self.use_cases is not None and len(self.use_cases) == 0:
            raise ValueError("use_cases must have at least one entry if not None")

        return self

    def has_subsequent_steps(self) -> bool:
        """
        return true iff there are any subsequent steps after this row, meaning: this is not a loose end of the graph
        """
        for sub_row in self.sub_rows:
            if sub_row.check_result.subsequent_step_number:
                if sub_row.check_result.subsequent_step_number != "Ende":
                    # "Ende" actually occurs in E_0003 or E_0025
                    return True
        return False


class MultiStepInstruction(BaseModel):
    """
    This class generally models plain text instructions that shall be applied to multiple steps in an EBD from a
    specified step number onwards. It'll be clearer with two examples.

    Example A:
    Sometimes, the checks described in the EBDs are not thought to be performed once per message, but once per MaLo.
    In German the instruction says: 'Je Marktlokation erfolgen die nachstehenden Prüfungen:'

    Example B:
    Sometimes the EBDs are not though to return only a single answer code but allow to collect multiple answer codes and
    return them all together. Technically this means: Don't exit the tree at the first sub row without a subsequent step
    but continue and perform the following checks as well.
    In German the instruction says:
    'Alle festgestellten Antworten sind anzugeben, soweit im Format möglich (maximal 8 Antwortcodes)*.'
    """

    model_config = ConfigDict(extra="forbid")

    first_step_number_affected: StepNumber
    """
    The first step number/row that is affected by the instruction. If the instruction occurs before e.g. step '4',
    then '4' is the first_step_number_affected.
    """
    instruction_text: str
    """
    Contains the instruction as plain text.
    Examples:
    'Alle festgestellten Antworten sind anzugeben, soweit...'
    'Je Marktlokation erfolgen die nachstehenden Prüfungen'
    """


class EbdTable(BaseModel):
    """
    A Table is a list of rows + some metadata
    """

    model_config = ConfigDict(extra="forbid")

    metadata: EbdTableMetaData
    """
    meta data about the table.
    """
    rows: list[EbdTableRow]
    """
    rows are the body of the table;
    might have 0 rows, if the EBD exists but is just a paragraph of text, no real table
    """
    # pylint: disable=duplicate-code
    multi_step_instructions: list[MultiStepInstruction] | None = None
    """
    If this is not None, it means that from some point in the EBD onwards, the user is thought to obey additional
    instructions. There might be more than one of these instructions in one EBD table.
    """

    @model_validator(mode="after")
    def validate_multi_step_instructions(self) -> "EbdTable":
        """Validate that multi_step_instructions has at least one entry if not None."""
        if self.multi_step_instructions is not None and len(self.multi_step_instructions) == 0:
            raise ValueError("multi_step_instructions must have at least one entry if not None")
        return self
