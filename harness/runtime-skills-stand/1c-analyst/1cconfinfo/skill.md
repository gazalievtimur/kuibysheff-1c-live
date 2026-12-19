---
name: 1cconfinfo
description: 1c configuration skill
---

# 1cconfinfo

> **Kuibysheff analyst:** для подтверждения имён объектов/форм УТ используй MCP **`conf_doc`** (skill `conf-doc`), не этот документ. Здесь — общий справочник раскладки XML-выгрузки; имена из примеров ЗУП **не** копировать в agreements.

## Overview

This skill provides comprehensive guidance for analyzing 1C:Enterprise configuration files (`.cf` / XML dump layout). It explains structure and organization patterns. It does **not** replace `conf_doc` MCP tools.

## Configuration Structure

### Main Configuration File

The [`Configuration.xml`](Configuration.xml) file serves as the root metadata descriptor containing:

- **Configuration metadata**: Name, version, vendor, compatibility mode
- **Default roles**: Lists roles assigned by default (e.g., `ПолныеПрава`, `АдминистраторСистемы`)
- **Child objects**: References to all configuration objects organized by type

### Configuration Object Types

The configuration contains the following object types (each stored in its own folder):

| Object Type | Folder Name | Description |
|-------------|-------------|-------------|
| Catalogs | `Catalogs/` | Reference data (Справочники) |
| Documents | `Documents/` | Business documents (Документы) |
| Information Registers | `InformationRegisters/` | Information registers (РегистрыСведений) |
| Accumulation Registers | `AccumulationRegisters/` | Accumulation registers (РегистрыНакопления) |
| Calculation Registers | `CalculationRegisters/` | Calculation registers (РегистрыРасчета) |
| Charts of Calculation Types | `ChartsOfCalculationTypes/` | Calculation type charts (ПланыВидовРасчета) |
| Charts of Characteristic Types | `ChartsOfCharacteristicTypes/` | Characteristic type charts (ПланыВидовХарактеристик) |
| Enumerations | `Enums/` | Enumerations (Перечисления) |
| Reports | `Reports/` | Reports (Отчеты) |
| Data Processors | `DataProcessors/` | Data processors (Обработки) |
| Common Modules | `CommonModules/` | Common modules (ОбщиеМодули) |
| Common Forms | `CommonForms/` | Common forms (ОбщиеФормы) |
| Common Commands | `CommonCommands/` | Common commands (ОбщиеКоманды) |
| Constants | `Constants/` | Constants (Константы) |
| Roles | `Roles/` | Roles (Роли) |
| Subsystems | `Subsystems/` | Subsystems (Подсистемы) |
| Functional Options | `FunctionalOptions/` | Functional options (ФункциональныеОпции) |
| HTTP Services | `HTTPServices/` | HTTP services |
| Web Services | `WebServices/` | Web services |
| Scheduled Jobs | `ScheduledJobs/` | Scheduled jobs (РегламентныеЗадания) |
| Document Journals | `DocumentJournals/` | Document journals (ЖурналыДокументов) |
| Document Numerators | `DocumentNumerators/` | Document numerators (НумераторыДокументов) |
| Exchange Plans | `ExchangePlans/` | Exchange plans (ПланыОбмена) |
| Business Processes | `BusinessProcesses/` | Business processes (БизнесПроцессы) |
| Tasks | `Tasks/` | Tasks (Задачи) |
| Defined Types | `DefinedTypes/` | Defined types (ОпределяемыеТипы) |
| Filter Criteria | `FilterCriteria/` | Filter criteria (КритерииОтбора) |
| Common Attributes | `CommonAttributes/` | Common attributes (ОбщиеРеквизиты) |
| Event Subscriptions | `EventSubscriptions/` | Event subscriptions (ПодпискиНаСобытия) |
| Session Parameters | `SessionParameters/` | Session parameters (ПараметрыСеанса) |
| Settings Storages | `SettingsStorages/` | Settings storages (ХранилищаНастроек) |
| Common Pictures | `CommonPictures/` | Common pictures (ОбщиеКартинки) |
| Common Templates | `CommonTemplates/` | Common templates (ОбщиеМакеты) |
| Style Items | `StyleItems/` | Style items (ЭлементыСтиля) |
| Command Groups | `CommandGroups/` | Command groups (ГруппыКоманд) |
| Integration Services | `IntegrationServices/` | Integration services |
| WS References | `WSReferences/` | WS references (WSСсылки) |
| XDTO Packages | `XDTOPackages/` | XDTO packages (ПакетыXDTO) |
| Languages | `Languages/` | Languages (Языки) |

## Object File Structure

Each configuration object is defined in an XML file located in its respective type folder.

### XML File Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<MetaDataObject xmlns="..." version="2.20">
  <ObjectType uuid="...">
    <InternalInfo>
      <!-- Generated types (Object, Ref, Manager, List, Selection, etc.) -->
      <xr:GeneratedType name="ObjectType.ObjectName" category="Object">
        <xr:TypeId>...</xr:TypeId>
        <xr:ValueId>...</xr:ValueId>
      </xr:GeneratedType>
    </InternalInfo>
    <Properties>
      <!-- Object properties -->
      <Name>ObjectName</Name>
      <Synonym>
        <v8:item>
          <v8:lang>ru</v8:lang>
          <v8:content>Display Name</v8:content>
        </v8:item>
      </Synonym>
      <Comment/>
      <!-- Additional properties specific to object type -->
    </Properties>
    <ChildObjects>
      <!-- Attributes, Tabular Sections, Forms, etc. -->
      <Attribute uuid="...">
        <Properties>
          <Name>AttributeName</Name>
          <Type>
            <v8:Type>cfg:CatalogRef.ReferenceCatalog</v8:Type>
          </Type>
          <!-- Additional attribute properties -->
        </Properties>
      </Attribute>
    </ChildObjects>
  </ObjectType>
</MetaDataObject>
```

### Key Object Properties

| Property | Description |
|----------|-------------|
| `Name` | Internal object name (used in code) |
| `Synonym` | Display name (localized) |
| `Comment` | Developer comments |
| `uuid` | Unique identifier |
| `TypeId`/`ValueId` | Generated type identifiers |

## Folder Structure for Individual Objects

Each object has a standardized folder structure:

```
ObjectType/ObjectName.xml          # Main object definition
ObjectType/ObjectName/Ext/          # Extensions folder
  ├── ManagerModule.bsl            # Manager module code
  ├── ObjectModule.bsl             # Object module code
  ├── Help.xml                    # Help definition
  └── Help/                      # Help content
      └── ru.html                # Russian help text
ObjectType/ObjectName/Forms/        # Forms folder
  ├── FormName.xml                # Form definition
  └── FormName/Ext/              # Form extensions
      ├── Form.xml               # Form structure
      ├── Form/Module.bsl        # Form module code
      ├── Help.xml              # Form help
      └── Help/ru.html         # Form help text
```

## Finding Object Information

### 1. Finding Object Attributes

**Method 1: Direct XML Search**
- Open the object's XML file (e.g., [`Catalogs/Сотрудники.xml`](Catalogs/Сотрудники.xml))
- Look for `<ChildObjects>` section
- Find `<Attribute>` elements

**Method 2: Using Configuration.xml**
- Search in [`Configuration.xml`](Configuration.xml) for object references
- Cross-reference with individual object files

### 2. Finding References to Other Objects

References are defined in the `<Type>` section of attributes:

```xml
<Type>
  <v8:Type>cfg:CatalogRef.ФизическиеЛица</v8:Type>
</Type>
```

Common reference types:
- `cfg:CatalogRef.CatalogName` - Reference to catalog
- `cfg:DocumentRef.DocumentName` - Reference to document
- `cfg:EnumRef.EnumName` - Reference to enumeration
- `cfg:InformationRegisterRef.RegisterName` - Reference to information register

### 3. Finding Tabular Sections

Tabular sections (Табличные части) are defined in `<ChildObjects>`:

```xml
<TabularSection uuid="...">
  <Properties>
    <Name>TabularSectionName</Name>
    <!-- Properties -->
  </Properties>
  <ChildObjects>
    <Attribute uuid="...">
      <!-- Column definitions -->
    </Attribute>
  </ChildObjects>
</TabularSection>
```

### 4. Finding Form Definitions

Forms are located in the `Forms/` subfolder of each object:
- Form definitions: `Forms/FormName.xml`
- Form structure: `Forms/FormName/Ext/Form.xml`
- Form code: `Forms/FormName/Ext/Form/Module.bsl`

## Role and Access Control Structure

### Role Files

Roles are defined in the [`Roles/`](Roles/) folder. Each role file contains:

```xml
<Role uuid="...">
  <Properties>
    <Name>RoleName</Name>
    <Synonym>
      <v8:item>
        <v8:lang>ru</v8:lang>
        <v8:content>Display Name</v8:content>
      </v8:item>
    </Synonym>
    <Comment/>
  </Properties>
</Role>
```

### Role Types

1. **System Roles**:
   - `ПолныеПрава` - Full rights (access to everything)
   - `АдминистраторСистемы` - System administrator

2. **Base Rights Roles** (БазовыеПрава):
   - `БазовыеПраваЗарплатаКадры` - Basic payroll and HR rights
   - `БазовыеПраваБСП` - Basic BSP rights
   - `БазовыеПраваБИА` - Basic BIA rights

3. **Functional Roles**:
   - Named by function (e.g., `ДобавлениеИзменениеБольничныхЛистов`)
   - Grant access to specific objects or operations

4. **Custom Roles** (бит_*):
   - Custom roles with specific prefixes
   - Example: `бит_ДобавлениеИзменениеДоверенности`

### Access Rights Configuration

Access rights in 1C:Enterprise are typically configured through:
1. **Role definitions** in XML files
2. **Functional options** that control feature availability
3. **Subsystem assignments** that organize access by functional area

**Note**: Detailed access rights (read/write/admin) are typically configured in the 1C:Enterprise Designer or through the database, not directly in the XML metadata files.

## Quick Reference Patterns

### Object Naming Conventions

| Pattern | Example | Meaning |
|---------|----------|----------|
| `ПрисоединенныеФайлы` suffix | `СотрудникиПрисоединенныеФайлы` | Attached files catalog for main object |
| `бит_` prefix | `бит_Доверенность` | Custom BIT company object |
| `Удалить` prefix | `УдалитьБанки` | Deprecated object marked for deletion |
| `адаптер_` prefix | `адаптер_ВходящиеСообщения` | Adapter object for integration |

### Finding Related Objects

To find objects related to a specific catalog/document:

1. **Search for references** in other XML files:
   ```bash
   grep -r "CatalogRef.Сотрудники" .
   ```

2. **Check tabular sections** that reference the object

3. **Look for forms** that include the object as an attribute

### Module Files

Module files (`.bsl`) contain 1C:Enterprise code:
- `ManagerModule.bsl` - Manager module (server-side logic)
- `ObjectModule.bsl` - Object module (event handlers)
- `Form/Module.bsl` - Form module (form-specific logic)

## Common Search Patterns

### Find all attributes of an object:
```xml
<!-- In ObjectName.xml, search for -->
<Attribute uuid="...">
```

### Find all forms for an object:
```bash
find ObjectType/ObjectName/Forms -name "*.xml"
```

### Find references to an object:
```bash
grep -r "CatalogRef.ObjectName" .
grep -r "DocumentRef.ObjectName" .
```

### Find all roles:
```bash
ls Roles/
```

## Tips for Efficient Analysis

1. **Start with Configuration.xml** to get an overview of all objects
2. **Use the folder structure** to quickly locate object types
3. **Look at the Ext folder** for module code that implements business logic
4. **Check Forms/Ext/Form.xml** for form structure and data bindings
5. **Use the uuid** to trace relationships between objects
6. **Pay attention to naming patterns** to understand object relationships

## Example: Analyzing the "Сотрудники" Catalog

**File**: [`Catalogs/Сотрудники.xml`](Catalogs/Сотрудники.xml)

**Key Attributes**:
- `ФизическоеЛицо` - Reference to physical person catalog
- `ГоловнойСотрудник` - Main employee reference
- `ДатаРождения` - Birth date
- `Пол` - Gender

**Tabular Sections**:
- `ДополнительныеРеквизиты` - Additional attributes
- `КонтактнаяИнформация` - Contact information

**Forms**:
- `ФормаЭлемента` - Element form
- `ФормаСписка` - List form
- `ЛичныеДанные` - Personal data form
- `НачисленияИУдержания` - Earnings and deductions form

## Additional Resources

- 1C:Enterprise Documentation: https://its.1c.ru/db/v8std
- 1C:Enterprise Developer Guide: https://its.1c.ru/db/metod8dev
- Configuration File Format: https://its.1c.ru/db/v838doc

## Запуск из профиля

У этого скила нет python-скрипта. Следуй тексту выше и не выдумывай файлы.
