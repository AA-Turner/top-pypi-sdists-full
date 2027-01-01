// Copyright 2021-Present Datadog, Inc. https://www.datadoghq.com/
// SPDX-License-Identifier: Apache-2.0


#ifndef DDOG_COMMON_H
#define DDOG_COMMON_H

#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define DDOG_CHARSLICE_C(string) \
/* NOTE: Compilation fails if you pass in a char* instead of a literal */ ((ddog_CharSlice){ .ptr = "" string, .len = sizeof(string) - 1 })

#define DDOG_CHARSLICE_C_BARE(string) \
/* NOTE: Compilation fails if you pass in a char* instead of a literal */ { .ptr = "" string, .len = sizeof(string) - 1 }

#if defined __GNUC__
#  define DDOG_GNUC_VERSION(major) __GNUC__ >= major
#else
#  define DDOG_GNUC_VERSION(major) (0)
#endif

#if defined __has_attribute
#  define DDOG_HAS_ATTRIBUTE(attribute, major) __has_attribute(attribute)
#else
#  define DDOG_HAS_ATTRIBUTE(attribute, major) DDOG_GNUC_VERSION(major)
#endif

#if defined(__cplusplus) && (__cplusplus >= 201703L)
#  define DDOG_CHECK_RETURN [[nodiscard]]
#elif defined(_Check_return_) /* SAL */
#  define DDOG_CHECK_RETURN _Check_return_
#elif DDOG_HAS_ATTRIBUTE(warn_unused_result, 4)
#  define DDOG_CHECK_RETURN __attribute__((__warn_unused_result__))
#else
#  define DDOG_CHECK_RETURN
#endif

#ifdef _WIN32
#define LIBDD_DLLIMPORT __declspec(dllimport)
#else
#define LIBDD_DLLIMPORT
#endif

/**
 * Default value for the timeout field in milliseconds.
 */
#define ddog_Endpoint_DEFAULT_TIMEOUT 3000

typedef struct ddog_Endpoint ddog_Endpoint;

/**
 * A shared handle to a [`MutableMetadata`].
 *
 * This is a cheap-to-clone `Arc<ArcSwap<MutableMetadata>>`: all clones observe the same
 * underlying value. See the
 * [module documentation](self) for the write/read protocol.
 */
typedef struct ddog_MutableMetadataHandle ddog_MutableMetadataHandle;

typedef struct ddog_Tag ddog_Tag;

typedef struct ddog_ArrayQueue {
  struct ddog_ArrayQueue *inner;
  void (*item_delete_fn)(void*);
} ddog_ArrayQueue;

/**
 * Holds the raw parts of a Rust Vec; it should only be created from Rust,
 * never from C.
 */
typedef struct ddog_Vec_U8 {
  const uint8_t *ptr;
  uintptr_t len;
  uintptr_t capacity;
} ddog_Vec_U8;

/**
 * Please treat this as opaque; do not reach into it, and especially don't
 * write into it! The most relevant APIs are:
 * * `ddog_Error_message`, to get the message as a slice.
 * * `ddog_Error_drop`.
 */
typedef struct ddog_Error {
  /**
   * This is a String stuffed into the vec.
   */
  struct ddog_Vec_U8 message;
} ddog_Error;

typedef enum ddog_ArrayQueue_NewResult_Tag {
  DDOG_ARRAY_QUEUE_NEW_RESULT_OK,
  DDOG_ARRAY_QUEUE_NEW_RESULT_ERR,
} ddog_ArrayQueue_NewResult_Tag;

typedef struct ddog_ArrayQueue_NewResult {
  ddog_ArrayQueue_NewResult_Tag tag;
  union {
    struct {
      struct ddog_ArrayQueue *ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_ArrayQueue_NewResult;

/**
 * Data structure for the result of the push() and force_push() functions.
 * force_push() replaces the oldest element if the queue is full, while push() returns the given
 * value if the queue is full. For push(), it's redundant to return the value since the caller
 * already has it, but it's returned for consistency with crossbeam API and with force_push().
 */
typedef enum ddog_ArrayQueue_PushResult_Tag {
  DDOG_ARRAY_QUEUE_PUSH_RESULT_OK,
  DDOG_ARRAY_QUEUE_PUSH_RESULT_FULL,
  DDOG_ARRAY_QUEUE_PUSH_RESULT_ERR,
} ddog_ArrayQueue_PushResult_Tag;

typedef struct ddog_ArrayQueue_PushResult {
  ddog_ArrayQueue_PushResult_Tag tag;
  union {
    struct {
      void *full;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_ArrayQueue_PushResult;

typedef enum ddog_ArrayQueue_PopResult_Tag {
  DDOG_ARRAY_QUEUE_POP_RESULT_OK,
  DDOG_ARRAY_QUEUE_POP_RESULT_EMPTY,
  DDOG_ARRAY_QUEUE_POP_RESULT_ERR,
} ddog_ArrayQueue_PopResult_Tag;

typedef struct ddog_ArrayQueue_PopResult {
  ddog_ArrayQueue_PopResult_Tag tag;
  union {
    struct {
      void *ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_ArrayQueue_PopResult;

typedef enum ddog_ArrayQueue_BoolResult_Tag {
  DDOG_ARRAY_QUEUE_BOOL_RESULT_OK,
  DDOG_ARRAY_QUEUE_BOOL_RESULT_ERR,
} ddog_ArrayQueue_BoolResult_Tag;

typedef struct ddog_ArrayQueue_BoolResult {
  ddog_ArrayQueue_BoolResult_Tag tag;
  union {
    struct {
      bool ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_ArrayQueue_BoolResult;

typedef enum ddog_ArrayQueue_UsizeResult_Tag {
  DDOG_ARRAY_QUEUE_USIZE_RESULT_OK,
  DDOG_ARRAY_QUEUE_USIZE_RESULT_ERR,
} ddog_ArrayQueue_UsizeResult_Tag;

typedef struct ddog_ArrayQueue_UsizeResult {
  ddog_ArrayQueue_UsizeResult_Tag tag;
  union {
    struct {
      uintptr_t ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_ArrayQueue_UsizeResult;

typedef struct ddog_Slice_CChar {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const char *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_Slice_CChar;

/**
 * Use to represent strings -- should be valid UTF-8.
 */
typedef struct ddog_Slice_CChar ddog_CharSlice;

typedef enum ddog_Option_Error_Tag {
  DDOG_OPTION_ERROR_SOME_ERROR,
  DDOG_OPTION_ERROR_NONE_ERROR,
} ddog_Option_Error_Tag;

typedef struct ddog_Option_Error {
  ddog_Option_Error_Tag tag;
  union {
    struct {
      struct ddog_Error some;
    };
  };
} ddog_Option_Error;

typedef struct ddog_Option_Error ddog_MaybeError;

/**
 * A generic result type for when an operation may fail,
 * but there's nothing to return in the case of success.
 */
typedef enum ddog_VoidResult_Tag {
  DDOG_VOID_RESULT_OK,
  DDOG_VOID_RESULT_ERR,
} ddog_VoidResult_Tag;

typedef struct ddog_VoidResult {
  ddog_VoidResult_Tag tag;
  union {
    struct {
      struct ddog_Error err;
    };
  };
} ddog_VoidResult;

typedef enum ddog_Option_U32_Tag {
  DDOG_OPTION_U32_SOME_U32,
  DDOG_OPTION_U32_NONE_U32,
} ddog_Option_U32_Tag;

typedef struct ddog_Option_U32 {
  ddog_Option_U32_Tag tag;
  union {
    struct {
      uint32_t some;
    };
  };
} ddog_Option_U32;

/**
 * A wrapper for returning owned strings from FFI
 */
typedef struct ddog_StringWrapper {
  /**
   * This is a String stuffed into the vec.
   */
  struct ddog_Vec_U8 message;
} ddog_StringWrapper;

/**
 * Holds the raw parts of a Rust Vec; it should only be created from Rust,
 * never from C.
 */
typedef struct ddog_Vec_Tag {
  const struct ddog_Tag *ptr;
  uintptr_t len;
  uintptr_t capacity;
} ddog_Vec_Tag;

typedef enum ddog_Vec_Tag_PushResult_Tag {
  DDOG_VEC_TAG_PUSH_RESULT_OK,
  DDOG_VEC_TAG_PUSH_RESULT_ERR,
} ddog_Vec_Tag_PushResult_Tag;

typedef struct ddog_Vec_Tag_PushResult {
  ddog_Vec_Tag_PushResult_Tag tag;
  union {
    struct {
      struct ddog_Error err;
    };
  };
} ddog_Vec_Tag_PushResult;

typedef struct ddog_Vec_Tag_ParseResult {
  struct ddog_Vec_Tag tags;
  struct ddog_Error *error_message;
} ddog_Vec_Tag_ParseResult;

#define ddog_prof_Set_SIZE_HINT (1024 * 1024)

/**
 * Sample types supported by Datadog's profilers.
 *
 * Variants are sourced from:
 * - **dd-trace-rb**: `stack_recorder.c` (`all_value_types`)
 * - **dd-trace-py**: `dd_wrapper/include/types.hpp`
 * - **dd-trace-php**: `profiling/src/profiling/samples.rs` (I/O profiling)
 * - **dd-trace-dotnet**: Sample type definitions for allocations, locks, CPU, walltime,
 *   exceptions, live objects, HTTP requests
 * - **pprof-nodejs**: `profile-serializer.ts` (value type functions)
 *
 * # Adding new types
 *
 * To prototype a new profile type without a libdatadog release, use one of
 * the `Custom1` through `Custom5` slots and configure its concrete `(type,
 * unit)` string pair on the profile before serialization. Once the type is
 * stable and agreed upon across profiler teams, add a dedicated variant here
 * so callers can use the type-safe path.
 */
typedef enum ddog_prof_SampleType {
  DDOG_PROF_SAMPLE_TYPE_ALLOC_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_ALLOC_SAMPLES_UNSCALED,
  DDOG_PROF_SAMPLE_TYPE_ALLOC_SIZE,
  DDOG_PROF_SAMPLE_TYPE_ALLOC_SPACE,
  DDOG_PROF_SAMPLE_TYPE_CPU_TIME,
  DDOG_PROF_SAMPLE_TYPE_CPU_SAMPLES,
  /**
   * Legacy: Use `CpuTime` instead for consistency with naming scheme
   */
  DDOG_PROF_SAMPLE_TYPE_CPU_LEGACY,
  /**
   * Legacy: Use `CpuSamples` instead for consistency with naming scheme
   */
  DDOG_PROF_SAMPLE_TYPE_CPU_SAMPLE_LEGACY,
  DDOG_PROF_SAMPLE_TYPE_EXCEPTION_SAMPLES,
  /**
   * Legacy: Use `ExceptionSamples` instead for consistency with naming scheme
   */
  DDOG_PROF_SAMPLE_TYPE_EXCEPTION_LEGACY,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_READ_SIZE,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_READ_SIZE_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_READ_TIME,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_READ_TIME_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_WRITE_SIZE,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_WRITE_SIZE_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_WRITE_TIME,
  DDOG_PROF_SAMPLE_TYPE_FILE_IO_WRITE_TIME_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_GPU_ALLOC_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_GPU_FLOPS,
  DDOG_PROF_SAMPLE_TYPE_GPU_FLOPS_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_GPU_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_GPU_SPACE,
  DDOG_PROF_SAMPLE_TYPE_GPU_TIME,
  DDOG_PROF_SAMPLE_TYPE_HEAP_LIVE_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_HEAP_LIVE_SIZE,
  DDOG_PROF_SAMPLE_TYPE_HEAP_SPACE,
  DDOG_PROF_SAMPLE_TYPE_INUSE_OBJECTS,
  DDOG_PROF_SAMPLE_TYPE_INUSE_SPACE,
  DDOG_PROF_SAMPLE_TYPE_LOCK_ACQUIRE,
  DDOG_PROF_SAMPLE_TYPE_LOCK_ACQUIRE_WAIT,
  DDOG_PROF_SAMPLE_TYPE_LOCK_COUNT,
  DDOG_PROF_SAMPLE_TYPE_LOCK_RELEASE,
  DDOG_PROF_SAMPLE_TYPE_LOCK_RELEASE_HOLD,
  DDOG_PROF_SAMPLE_TYPE_LOCK_TIME,
  /**
   * Legacy: Use `InuseObjects` instead for consistency with naming scheme
   */
  DDOG_PROF_SAMPLE_TYPE_OBJECTS_LEGACY,
  DDOG_PROF_SAMPLE_TYPE_REQUEST_TIME,
  DDOG_PROF_SAMPLE_TYPE_SAMPLE,
  DDOG_PROF_SAMPLE_TYPE_TRACEPOINT,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_READ_SIZE,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_READ_SIZE_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_READ_TIME,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_READ_TIME_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_WRITE_SIZE,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_WRITE_SIZE_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_WRITE_TIME,
  DDOG_PROF_SAMPLE_TYPE_SOCKET_WRITE_TIME_SAMPLES,
  /**
   * Legacy: Use specific space variants (`InuseSpace`, `HeapSpace`, `AllocSpace`) instead
   */
  DDOG_PROF_SAMPLE_TYPE_SPACE_LEGACY,
  DDOG_PROF_SAMPLE_TYPE_TIMELINE,
  DDOG_PROF_SAMPLE_TYPE_WALL_SAMPLES,
  DDOG_PROF_SAMPLE_TYPE_WALL_TIME,
  /**
   * Legacy: Use `WallTime` instead for consistency with naming scheme
   */
  DDOG_PROF_SAMPLE_TYPE_WALL_LEGACY,
  /**
   * Custom profile type slot. Configure its concrete `(type, unit)` on the profile before
   * serialization.
   */
  DDOG_PROF_SAMPLE_TYPE_CUSTOM1,
  /**
   * Custom profile type slot. Configure its concrete `(type, unit)` on the profile before
   * serialization.
   */
  DDOG_PROF_SAMPLE_TYPE_CUSTOM2,
  /**
   * Custom profile type slot. Configure its concrete `(type, unit)` on the profile before
   * serialization.
   */
  DDOG_PROF_SAMPLE_TYPE_CUSTOM3,
  /**
   * Custom profile type slot. Configure its concrete `(type, unit)` on the profile before
   * serialization.
   */
  DDOG_PROF_SAMPLE_TYPE_CUSTOM4,
  /**
   * Custom profile type slot. Configure its concrete `(type, unit)` on the profile before
   * serialization.
   */
  DDOG_PROF_SAMPLE_TYPE_CUSTOM5,
  /**
   * Time spent in garbage collection.
   */
  DDOG_PROF_SAMPLE_TYPE_GC_TIME,
  /**
   * Number of garbage-collection samples / pause events.
   */
  DDOG_PROF_SAMPLE_TYPE_GC_SAMPLES,
} ddog_prof_SampleType;

typedef enum ddog_prof_Utf8Option {
  /**
   * The string is assumed to be valid UTF-8. If it's not, the behavior
   * is undefined.
   */
  DDOG_PROF_UTF8_OPTION_ASSUME,
  /**
   * The string is converted to UTF-8 using lossy conversion.
   */
  DDOG_PROF_UTF8_OPTION_CONVERT_LOSSY,
  /**
   * The string is validated to be UTF-8. If it's not, an error is
   * returned.
   */
  DDOG_PROF_UTF8_OPTION_VALIDATE,
} ddog_prof_Utf8Option;

typedef struct ddog_OpaqueCancellationToken ddog_OpaqueCancellationToken;

typedef struct ddog_prof_EncodedProfile ddog_prof_EncodedProfile;

typedef struct ddog_prof_ExporterManager ddog_prof_ExporterManager;

typedef struct ddog_prof_Exporter ddog_prof_Exporter;

/**
 * `ProfilesDictionary` contains data which are common to multiple profiles,
 * whether that's multiple profiles simultaneously or multiple profiles
 * through time.
 *
 * The current implementation is thread-safe, though there has been some
 * discussion about making that optional, as some libraries will call these
 * APIs in places where a mutex is already employed.
 */
typedef struct ddog_prof_ProfilesDictionary ddog_prof_ProfilesDictionary;

/**
 * A tag is a combination of a wire_type, stored in the least significant
 * three bits, and the field number that is defined in the .proto file.
 */
typedef struct ddog_Tag ddog_Tag;

typedef struct ddog_Slice_U8 {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const uint8_t *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_Slice_U8;

/**
 * Use to represent bytes -- does not need to be valid UTF-8.
 */
typedef struct ddog_Slice_U8 ddog_ByteSlice;

typedef struct ddog_prof_Exporter_File {
  ddog_CharSlice name;
  ddog_ByteSlice file;
} ddog_prof_Exporter_File;

typedef struct ddog_prof_Exporter_Slice_File {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_Exporter_File *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Exporter_Slice_File;

typedef enum ddog_prof_Endpoint_Tag {
  DDOG_PROF_ENDPOINT_AGENT,
  DDOG_PROF_ENDPOINT_AGENTLESS,
  DDOG_PROF_ENDPOINT_FILE,
} ddog_prof_Endpoint_Tag;

typedef struct ddog_prof_Endpoint_ddog_prof_Agent_Body {
  ddog_CharSlice _0;
  uint64_t _1;
  bool _2;
} ddog_prof_Endpoint_ddog_prof_Agent_Body;

typedef struct ddog_prof_Endpoint_ddog_prof_Agentless_Body {
  ddog_CharSlice _0;
  ddog_CharSlice _1;
  uint64_t _2;
  bool _3;
} ddog_prof_Endpoint_ddog_prof_Agentless_Body;

typedef struct ddog_prof_Endpoint {
  ddog_prof_Endpoint_Tag tag;
  union {
    ddog_prof_Endpoint_ddog_prof_Agent_Body AGENT;
    ddog_prof_Endpoint_ddog_prof_Agentless_Body AGENTLESS;
    struct {
      ddog_CharSlice file;
    };
  };
} ddog_prof_Endpoint;

/**
 * Represents an object that should only be referred to by its handle.
 * Do not access its member for any reason, only use the C API functions on this struct.
 */
typedef struct ddog_prof_ProfileExporter {
  struct ddog_prof_Exporter *inner;
} ddog_prof_ProfileExporter;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_ProfileExporter_Result_Tag {
  DDOG_PROF_PROFILE_EXPORTER_RESULT_OK_HANDLE_PROFILE_EXPORTER,
  DDOG_PROF_PROFILE_EXPORTER_RESULT_ERR_HANDLE_PROFILE_EXPORTER,
} ddog_prof_ProfileExporter_Result_Tag;

typedef struct ddog_prof_ProfileExporter_Result {
  ddog_prof_ProfileExporter_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_ProfileExporter ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_ProfileExporter_Result;

typedef struct ddog_HttpStatus {
  uint16_t code;
} ddog_HttpStatus;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_Result_HttpStatus_Tag {
  DDOG_PROF_RESULT_HTTP_STATUS_OK_HTTP_STATUS,
  DDOG_PROF_RESULT_HTTP_STATUS_ERR_HTTP_STATUS,
} ddog_prof_Result_HttpStatus_Tag;

typedef struct ddog_prof_Result_HttpStatus {
  ddog_prof_Result_HttpStatus_Tag tag;
  union {
    struct {
      struct ddog_HttpStatus ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Result_HttpStatus;

/**
 * Represents an object that should only be referred to by its handle.
 * Do not access its member for any reason, only use the C API functions on this struct.
 */
typedef struct ddog_prof_EncodedProfile {
  struct ddog_prof_EncodedProfile *inner;
} ddog_prof_EncodedProfile;

typedef struct ddog_OpaqueCancellationToken ddog_prof_TokioCancellationToken;

/**
 * Represents an object that should only be referred to by its handle.
 * Do not access its member for any reason, only use the C API functions on this struct.
 */
typedef struct ddog_CancellationToken {
  ddog_prof_TokioCancellationToken *inner;
} ddog_CancellationToken;

/**
 * Represents an object that should only be referred to by its handle.
 * Do not access its member for any reason, only use the C API functions on this struct.
 */
typedef struct ddog_prof_Handle_ExporterManager {
  struct ddog_prof_ExporterManager *inner;
} ddog_prof_Handle_ExporterManager;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_Result_HandleExporterManager_Tag {
  DDOG_PROF_RESULT_HANDLE_EXPORTER_MANAGER_OK_HANDLE_EXPORTER_MANAGER,
  DDOG_PROF_RESULT_HANDLE_EXPORTER_MANAGER_ERR_HANDLE_EXPORTER_MANAGER,
} ddog_prof_Result_HandleExporterManager_Tag;

typedef struct ddog_prof_Result_HandleExporterManager {
  ddog_prof_Result_HandleExporterManager_Tag tag;
  union {
    struct {
      struct ddog_prof_Handle_ExporterManager ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Result_HandleExporterManager;

/**
 * Represents the result of an operation that either succeeds with no value, or fails with an
 * error message. This is like `Result<(), Cow<'static, CStr>` except its representation is
 * smaller, and is FFI-stable.
 *
 * The OK status is guaranteed to have a representation of `{ 0, null }`.
 *
 * # Ownership
 *
 * A `ProfileStatus` owns its error message data. When a `ProfileStatus` with an error is
 * created, it takes ownership of the error string (either as a static reference or heap
 * allocation). The caller is responsible for eventually calling [`ddog_prof_Status_drop`] to
 * free any heap-allocated memory. This is safe to call on OK as well.
 *
 * # FFI Safety
 *
 * This type is `#[repr(C)]` and safe to pass across FFI boundaries. The C side must treat the
 * `.flags` as opaque and use API functions; the `.err` field is guaranteed to be null when the
 * `ProfileStatus` is OK, and on Err it will be non-null pointer to a UTF8 encoded string which
 * has a null  terminator.
 */
typedef struct ddog_prof_Status {
  /**
   * Bitflags indicating the storage type of the error message.
   * This is only meaningful when `err` is non-null. When `err` is
   * null (indicating OK), this field SHOULD be zero. Currently, only one
   * bit is used `IS_ALLOCATED_MASK`, which determines whether the error
   * message is owned or statically borrowed.
   * In the future, we may store error codes in here as well.
   */
  size_t flags;
  /**
   * Pointer to a null-terminated UTF-8 error message string.
   * - If null this indicates OK (success). This is an FFI guarantee.
   * - If non-null and allocated bit is clear: points to static data with `'static` lifetime.
   * - If non-null and allocated bit is set: points to owned heap-allocated data.
   *
   * # Safety Invariant
   *
   * When non-null, `err` must point to a valid, null-terminated C string in UTF-8 encoding.
   * The pointer remains valid for the lifetime of this `ProfileStatus` or until
   * [`ddog_prof_Status_drop`] is called.
   */
  const char *err;
} ddog_prof_Status;
#define ddog_prof_Status_OK (ddog_prof_Status){ .flags = 0, .err = (ddog_prof_null){  } }

/**
 * Represents a profile. Do not access its member for any reason, only use
 * the C API functions on this struct.
 */
typedef struct ddog_prof_Profile {
  struct ddog_prof_Profile *inner;
} ddog_prof_Profile;
/**
 * When testing on some profiles that can't be shared publicly,
 * level 1 provided better compressed files while taking less or equal
 * time compared to lz4.
 */
#define ddog_prof_Profile_COMPRESSION_LEVEL 1

/**
 * Returned by [ddog_prof_Profile_new].
 */
typedef enum ddog_prof_Profile_NewResult_Tag {
  DDOG_PROF_PROFILE_NEW_RESULT_OK,
  DDOG_PROF_PROFILE_NEW_RESULT_ERR,
} ddog_prof_Profile_NewResult_Tag;

typedef struct ddog_prof_Profile_NewResult {
  ddog_prof_Profile_NewResult_Tag tag;
  union {
    struct {
      struct ddog_prof_Profile ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Profile_NewResult;

typedef struct ddog_prof_Slice_SampleType {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const enum ddog_prof_SampleType *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_SampleType;

typedef struct ddog_prof_Period {
  enum ddog_prof_SampleType sample_type;
  int64_t value;
} ddog_prof_Period;

typedef struct ddog_prof_ManagedStringStorage {
  const void *inner;
} ddog_prof_ManagedStringStorage;

/**
 * A generic result type for when a profiling operation may fail, but there's
 * nothing to return in the case of success.
 */
typedef enum ddog_prof_Profile_Result_Tag {
  DDOG_PROF_PROFILE_RESULT_OK,
  DDOG_PROF_PROFILE_RESULT_ERR,
} ddog_prof_Profile_Result_Tag;

typedef struct ddog_prof_Profile_Result {
  ddog_prof_Profile_Result_Tag tag;
  union {
    struct {
      /**
       * Do not use the value of Ok. This value only exists to overcome
       * Rust -> C code generation.
       */
      bool ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Profile_Result;

typedef struct ddog_prof_ManagedStringId {
  uint32_t value;
} ddog_prof_ManagedStringId;

typedef struct ddog_prof_Mapping {
  /**
   * Address at which the binary (or DLL) is loaded into memory.
   */
  uint64_t memory_start;
  /**
   * The limit of the address range occupied by this mapping.
   */
  uint64_t memory_limit;
  /**
   * Offset in the binary that corresponds to the first mapped address.
   */
  uint64_t file_offset;
  /**
   * The object this entry is loaded from.  This can be a filename on
   * disk for the main binary and shared libraries, or virtual
   * abstractions like "\[vdso\]".
   */
  ddog_CharSlice filename;
  struct ddog_prof_ManagedStringId filename_id;
  /**
   * A string that uniquely identifies a particular program version
   * with high probability. E.g., for binaries generated by GNU tools,
   * it could be the contents of the .note.gnu.build-id field.
   */
  ddog_CharSlice build_id;
  struct ddog_prof_ManagedStringId build_id_id;
} ddog_prof_Mapping;

typedef struct ddog_prof_Function {
  /**
   * Name of the function, in human-readable form if available.
   */
  ddog_CharSlice name;
  struct ddog_prof_ManagedStringId name_id;
  /**
   * Name of the function, as identified by the system.
   * For instance, it can be a C++ mangled name.
   */
  ddog_CharSlice system_name;
  struct ddog_prof_ManagedStringId system_name_id;
  /**
   * Source file containing the function.
   */
  ddog_CharSlice filename;
  struct ddog_prof_ManagedStringId filename_id;
} ddog_prof_Function;

typedef struct ddog_prof_Location {
  /**
   * todo: how to handle unknown mapping?
   */
  struct ddog_prof_Mapping mapping;
  struct ddog_prof_Function function;
  /**
   * The instruction address for this location, if available.  It
   * should be within [Mapping.memory_start...Mapping.memory_limit]
   * for the corresponding mapping. A non-leaf address may be in the
   * middle of a call instruction. It is up to display tools to find
   * the beginning of the instruction if necessary.
   */
  uint64_t address;
  int64_t line;
} ddog_prof_Location;

typedef struct ddog_prof_Slice_Location {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_Location *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_Location;

typedef struct ddog_Slice_I64 {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const int64_t *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_Slice_I64;

typedef struct ddog_prof_Label {
  ddog_CharSlice key;
  struct ddog_prof_ManagedStringId key_id;
  /**
   * At most one of the following must be present
   */
  ddog_CharSlice str;
  struct ddog_prof_ManagedStringId str_id;
  int64_t num;
  /**
   * Should only be present when num is present.
   * Specifies the units of num.
   * Use arbitrary string (for example, "requests") as a custom count unit.
   * If no unit is specified, consumer may apply heuristic to deduce the unit.
   * Consumers may also  interpret units like "bytes" and "kilobytes" as memory
   * units and units like "seconds" and "nanoseconds" as time units,
   * and apply appropriate unit conversions to these.
   */
  ddog_CharSlice num_unit;
  struct ddog_prof_ManagedStringId num_unit_id;
} ddog_prof_Label;

typedef struct ddog_prof_Slice_Label {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_Label *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_Label;

typedef struct ddog_prof_Sample {
  /**
   * The leaf is at locations\[0\].
   */
  struct ddog_prof_Slice_Location locations;
  /**
   * The type and unit of each value is defined by the corresponding
   * entry in Profile.sample_type. All samples must have the same
   * number of values, the same as the length of Profile.sample_type.
   * When aggregating multiple samples into a single sample, the
   * result has a list of values that is the element-wise sum of the
   * lists of the originals.
   */
  struct ddog_Slice_I64 values;
  /**
   * label includes additional context for this sample. It can include
   * things like a thread id, allocation size, etc
   */
  struct ddog_prof_Slice_Label labels;
} ddog_prof_Sample;

/**
 * Represents what StringIds point to. Its definition is intentionally
 * obscured; the actual layout is being hidden. This is here so that
 * cbindgen will generate a unique type as opposed to relying on `void *` or
 * similar. We want StringId2, FunctionId2, and MappingId2 to all point to
 * unique so that compilers will distinguish between them and provide some
 * type safety.
 */
typedef struct ddog_prof_StringHeader {
  uint8_t _0;
} ddog_prof_StringHeader;

/**
 * An FFI-safe version of the Mapping which allows null. Be sure to maintain
 * layout-compatibility with it, except that StringId2 may be null.
 */
typedef struct ddog_prof_Mapping2 {
  uint64_t memory_start;
  uint64_t memory_limit;
  uint64_t file_offset;
  ddog_prof_StringId2 filename;
  ddog_prof_StringId2 build_id;
} ddog_prof_Mapping2;

/**
 * An FFI-safe version of the Function which allows null. Be sure to maintain
 * layout-compatibility with it, except that StringId2 may be null.
 *
 * Equality and hashing are defined by pointer identity, so they are only
 * meaningful when comparing ids that originate from the same
 * `ProfilesDictionary`.
 */
typedef struct ddog_prof_Function2 {
  ddog_prof_StringId2 name;
  ddog_prof_StringId2 system_name;
  ddog_prof_StringId2 file_name;
} ddog_prof_Function2;

/**
 * A location keyed by `MappingId2`/`FunctionId2` handles.
 *
 * `Eq`/`Hash` comparisons use those handle values, so they are intended for
 * data that comes from the same `ProfilesDictionary`.
 */
typedef struct ddog_prof_Location2 {
  ddog_prof_MappingId2 mapping;
  ddog_prof_FunctionId2 function;
  /**
   * The instruction address for this location, if available.  It
   * should be within [Mapping.memory_start...Mapping.memory_limit]
   * for the corresponding mapping. A non-leaf address may be in the
   * middle of a call instruction. It is up to display tools to find
   * the beginning of the instruction if necessary.
   */
  uint64_t address;
  int64_t line;
} ddog_prof_Location2;

typedef struct ddog_prof_Slice_Location2 {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_Location2 *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_Location2;

typedef struct ddog_prof_Label2 {
  ddog_prof_StringId2 key;
  /**
   * At most one of `.str` and `.num` should not be empty.
   */
  ddog_CharSlice str;
  int64_t num;
  /**
   * Should only be present when num is present.
   * Specifies the units of num.
   * Use arbitrary string (for example, "requests") as a custom count unit.
   * If no unit is specified, consumer may apply heuristic to deduce the unit.
   * Consumers may also  interpret units like "bytes" and "kilobytes" as memory
   * units and units like "seconds" and "nanoseconds" as time units,
   * and apply appropriate unit conversions to these.
   */
  ddog_CharSlice num_unit;
} ddog_prof_Label2;

typedef struct ddog_prof_Slice_Label2 {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_Label2 *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_Label2;

typedef struct ddog_prof_Sample2 {
  /**
   * The leaf is at locations\[0\].
   */
  struct ddog_prof_Slice_Location2 locations;
  /**
   * The type and unit of each value is defined by the corresponding
   * entry in Profile.sample_type. All samples must have the same
   * number of values, the same as the length of Profile.sample_type.
   * When aggregating multiple samples into a single sample, the
   * result has a list of values that is the element-wise sum of the
   * lists of the originals.
   */
  struct ddog_Slice_I64 values;
  /**
   * label includes additional context for this sample. It can include
   * things like a thread id, allocation size, etc
   */
  struct ddog_prof_Slice_Label2 labels;
} ddog_prof_Sample2;

typedef struct ddog_prof_Slice_Usize {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const uintptr_t *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_Usize;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_EncodedProfile_Result_Tag {
  DDOG_PROF_ENCODED_PROFILE_RESULT_OK_HANDLE_ENCODED_PROFILE,
  DDOG_PROF_ENCODED_PROFILE_RESULT_ERR_HANDLE_ENCODED_PROFILE,
} ddog_prof_EncodedProfile_Result_Tag;

typedef struct ddog_prof_EncodedProfile_Result {
  ddog_prof_EncodedProfile_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_EncodedProfile ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_EncodedProfile_Result;

/**
 * Represents time since the Unix Epoch in seconds plus nanoseconds.
 */
typedef struct ddog_Timespec {
  int64_t seconds;
  uint32_t nanoseconds;
} ddog_Timespec;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_Result_ByteSlice_Tag {
  DDOG_PROF_RESULT_BYTE_SLICE_OK_BYTE_SLICE,
  DDOG_PROF_RESULT_BYTE_SLICE_ERR_BYTE_SLICE,
} ddog_prof_Result_ByteSlice_Tag;

typedef struct ddog_prof_Result_ByteSlice {
  ddog_prof_Result_ByteSlice_Tag tag;
  union {
    struct {
      ddog_ByteSlice ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Result_ByteSlice;

typedef enum ddog_prof_Profile_SerializeResult_Tag {
  DDOG_PROF_PROFILE_SERIALIZE_RESULT_OK,
  DDOG_PROF_PROFILE_SERIALIZE_RESULT_ERR,
} ddog_prof_Profile_SerializeResult_Tag;

typedef struct ddog_prof_Profile_SerializeResult {
  ddog_prof_Profile_SerializeResult_Tag tag;
  union {
    struct {
      struct ddog_prof_EncodedProfile ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Profile_SerializeResult;

/**
 * Opaque identifier for the profiler generation
 */
typedef struct ddog_prof_Generation {
  uint64_t id;
} ddog_prof_Generation;

typedef struct OpaqueFunctionId {
  uint32_t _0;
} OpaqueFunctionId;

typedef struct ddog_prof_FunctionId {
  struct ddog_prof_Generation generation;
  struct OpaqueFunctionId id;
} ddog_prof_FunctionId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_FunctionId_Result_Tag {
  DDOG_PROF_FUNCTION_ID_RESULT_OK_GENERATIONAL_ID_FUNCTION_ID,
  DDOG_PROF_FUNCTION_ID_RESULT_ERR_GENERATIONAL_ID_FUNCTION_ID,
} ddog_prof_FunctionId_Result_Tag;

typedef struct ddog_prof_FunctionId_Result {
  ddog_prof_FunctionId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_FunctionId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_FunctionId_Result;

/**
 * Represents an offset into the Profile's string table. Note that it cannot
 * exceed u32 because an entire protobuf message must not be larger than or
 * equal to 2 GiB. By the time you encode the tag and length prefix for each
 * string, there's no way to get this many unique-ish strings without first
 * exceeding the protobuf 2 GiB limit.
 *
 * A value of 0 means "no string" or "empty string" (they are synonymous).
 */
typedef struct OpaqueStringId {
  uint32_t offset;
} OpaqueStringId;
#define OpaqueStringId_ZERO (OpaqueStringId){  }

typedef struct OpaqueStringId OpaqueStringId;

typedef struct ddog_prof_StringId {
  struct ddog_prof_Generation generation;
  OpaqueStringId id;
} ddog_prof_StringId;

typedef struct OpaqueLabelId {
  uint32_t _0;
} OpaqueLabelId;

typedef struct ddog_prof_LabelId {
  struct ddog_prof_Generation generation;
  struct OpaqueLabelId id;
} ddog_prof_LabelId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_LabelId_Result_Tag {
  DDOG_PROF_LABEL_ID_RESULT_OK_GENERATIONAL_ID_LABEL_ID,
  DDOG_PROF_LABEL_ID_RESULT_ERR_GENERATIONAL_ID_LABEL_ID,
} ddog_prof_LabelId_Result_Tag;

typedef struct ddog_prof_LabelId_Result {
  ddog_prof_LabelId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_LabelId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_LabelId_Result;

typedef struct OpaqueLabelSetId {
  uint32_t _0;
} OpaqueLabelSetId;

typedef struct ddog_prof_LabelSetId {
  struct ddog_prof_Generation generation;
  struct OpaqueLabelSetId id;
} ddog_prof_LabelSetId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_LabelSetId_Result_Tag {
  DDOG_PROF_LABEL_SET_ID_RESULT_OK_GENERATIONAL_ID_LABEL_SET_ID,
  DDOG_PROF_LABEL_SET_ID_RESULT_ERR_GENERATIONAL_ID_LABEL_SET_ID,
} ddog_prof_LabelSetId_Result_Tag;

typedef struct ddog_prof_LabelSetId_Result {
  ddog_prof_LabelSetId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_LabelSetId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_LabelSetId_Result;

typedef struct ddog_prof_Slice_LabelId {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_LabelId *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_LabelId;

typedef struct OpaqueLocationId {
  uint32_t _0;
} OpaqueLocationId;

typedef struct ddog_prof_LocationId {
  struct ddog_prof_Generation generation;
  struct OpaqueLocationId id;
} ddog_prof_LocationId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_LocationId_Result_Tag {
  DDOG_PROF_LOCATION_ID_RESULT_OK_GENERATIONAL_ID_LOCATION_ID,
  DDOG_PROF_LOCATION_ID_RESULT_ERR_GENERATIONAL_ID_LOCATION_ID,
} ddog_prof_LocationId_Result_Tag;

typedef struct ddog_prof_LocationId_Result {
  ddog_prof_LocationId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_LocationId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_LocationId_Result;

typedef struct OpaqueMappingId {
  uint32_t _0;
} OpaqueMappingId;

typedef struct ddog_prof_MappingId {
  struct ddog_prof_Generation generation;
  struct OpaqueMappingId id;
} ddog_prof_MappingId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_StringId_Result_Tag {
  DDOG_PROF_STRING_ID_RESULT_OK_GENERATIONAL_ID_STRING_ID,
  DDOG_PROF_STRING_ID_RESULT_ERR_GENERATIONAL_ID_STRING_ID,
} ddog_prof_StringId_Result_Tag;

typedef struct ddog_prof_StringId_Result {
  ddog_prof_StringId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_StringId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_StringId_Result;

typedef struct ddog_prof_Slice_ManagedStringId {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_ManagedStringId *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_ManagedStringId;

typedef struct ddog_prof_MutSlice_GenerationalIdStringId {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  struct ddog_prof_StringId *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_MutSlice_GenerationalIdStringId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_MappingId_Result_Tag {
  DDOG_PROF_MAPPING_ID_RESULT_OK_GENERATIONAL_ID_MAPPING_ID,
  DDOG_PROF_MAPPING_ID_RESULT_ERR_GENERATIONAL_ID_MAPPING_ID,
} ddog_prof_MappingId_Result_Tag;

typedef struct ddog_prof_MappingId_Result {
  ddog_prof_MappingId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_MappingId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_MappingId_Result;

typedef struct OpaqueStackTraceId {
  uint32_t _0;
} OpaqueStackTraceId;

typedef struct ddog_prof_StackTraceId {
  struct ddog_prof_Generation generation;
  struct OpaqueStackTraceId id;
} ddog_prof_StackTraceId;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_StackTraceId_Result_Tag {
  DDOG_PROF_STACK_TRACE_ID_RESULT_OK_GENERATIONAL_ID_STACK_TRACE_ID,
  DDOG_PROF_STACK_TRACE_ID_RESULT_ERR_GENERATIONAL_ID_STACK_TRACE_ID,
} ddog_prof_StackTraceId_Result_Tag;

typedef struct ddog_prof_StackTraceId_Result {
  ddog_prof_StackTraceId_Result_Tag tag;
  union {
    struct {
      struct ddog_prof_StackTraceId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_StackTraceId_Result;

typedef struct ddog_prof_Slice_LocationId {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const struct ddog_prof_LocationId *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_LocationId;

typedef struct ddog_prof_Slice_CharSlice {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  const ddog_CharSlice *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_Slice_CharSlice;

/**
 * A generic result type for when an operation may fail,
 * or may return `<T>` in case of success.
 */
typedef enum ddog_prof_Result_Generation_Tag {
  DDOG_PROF_RESULT_GENERATION_OK_GENERATION,
  DDOG_PROF_RESULT_GENERATION_ERR_GENERATION,
} ddog_prof_Result_Generation_Tag;

typedef struct ddog_prof_Result_Generation {
  ddog_prof_Result_Generation_Tag tag;
  union {
    struct {
      struct ddog_prof_Generation ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_Result_Generation;

typedef struct ddog_prof_MutSlice_StringId2 {
  /**
   * Should be non-null and suitably aligned for the underlying type. It is
   * allowed but not recommended for the pointer to be null when the len is
   * zero.
   */
  ddog_prof_StringId2 *ptr;
  /**
   * The number of elements (not bytes) that `.ptr` points to. Must be less
   * than or equal to [isize::MAX].
   */
  uintptr_t len;
} ddog_prof_MutSlice_StringId2;

typedef enum ddog_prof_ManagedStringStorageNewResult_Tag {
  DDOG_PROF_MANAGED_STRING_STORAGE_NEW_RESULT_OK,
  DDOG_PROF_MANAGED_STRING_STORAGE_NEW_RESULT_ERR,
} ddog_prof_ManagedStringStorageNewResult_Tag;

typedef struct ddog_prof_ManagedStringStorageNewResult {
  ddog_prof_ManagedStringStorageNewResult_Tag tag;
  union {
    struct {
      struct ddog_prof_ManagedStringStorage ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_ManagedStringStorageNewResult;

typedef enum ddog_prof_ManagedStringStorageInternResult_Tag {
  DDOG_PROF_MANAGED_STRING_STORAGE_INTERN_RESULT_OK,
  DDOG_PROF_MANAGED_STRING_STORAGE_INTERN_RESULT_ERR,
} ddog_prof_ManagedStringStorageInternResult_Tag;

typedef struct ddog_prof_ManagedStringStorageInternResult {
  ddog_prof_ManagedStringStorageInternResult_Tag tag;
  union {
    struct {
      struct ddog_prof_ManagedStringId ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_prof_ManagedStringStorageInternResult;

typedef enum ddog_prof_Option_Error_Tag {
  DDOG_PROF_OPTION_ERROR_SOME_ERROR,
  DDOG_PROF_OPTION_ERROR_NONE_ERROR,
} ddog_prof_Option_Error_Tag;

typedef struct ddog_prof_Option_Error {
  ddog_prof_Option_Error_Tag tag;
  union {
    struct {
      struct ddog_Error some;
    };
  };
} ddog_prof_Option_Error;

typedef struct ddog_prof_Option_Error ddog_prof_MaybeError;

typedef enum ddog_StringWrapperResult_Tag {
  DDOG_STRING_WRAPPER_RESULT_OK,
  DDOG_STRING_WRAPPER_RESULT_ERR,
} ddog_StringWrapperResult_Tag;

typedef struct ddog_StringWrapperResult {
  ddog_StringWrapperResult_Tag tag;
  union {
    struct {
      struct ddog_StringWrapper ok;
    };
    struct {
      struct ddog_Error err;
    };
  };
} ddog_StringWrapperResult;

typedef struct ddog_prof_StringId ddog_prof_StringId;

#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

/**
 * Creates a new ArrayQueue with the given capacity and item_delete_fn.
 * The item_delete_fn is called when an item is dropped from the queue.
 */
DDOG_CHECK_RETURN
struct ddog_ArrayQueue_NewResult ddog_ArrayQueue_new(uintptr_t capacity,
                                                     void (*item_delete_fn)(void*));

/**
 * Drops the ArrayQueue.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
void ddog_ArrayQueue_drop(struct ddog_ArrayQueue *queue);

/**
 * Pushes an item into the ArrayQueue. It returns the given value if the queue is full.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new. The value
 * is null or points to a valid memory location that can be deallocated by the item_delete_fn.
 */
struct ddog_ArrayQueue_PushResult ddog_ArrayQueue_push(const struct ddog_ArrayQueue *queue_ptr,
                                                       void *value);

/**
 * Pushes an element into the queue, replacing the oldest element if necessary.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new. The value
 * is null or points to a valid memory location that can be deallocated by the item_delete_fn.
 */
DDOG_CHECK_RETURN
struct ddog_ArrayQueue_PushResult ddog_ArrayQueue_force_push(const struct ddog_ArrayQueue *queue_ptr,
                                                             void *value);

/**
 * Pops an item from the ArrayQueue.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
DDOG_CHECK_RETURN
struct ddog_ArrayQueue_PopResult ddog_ArrayQueue_pop(const struct ddog_ArrayQueue *queue_ptr);

/**
 * Checks if the ArrayQueue is empty.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
struct ddog_ArrayQueue_BoolResult ddog_ArrayQueue_is_empty(const struct ddog_ArrayQueue *queue_ptr);

/**
 * Returns the length of the ArrayQueue.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
struct ddog_ArrayQueue_UsizeResult ddog_ArrayQueue_len(const struct ddog_ArrayQueue *queue_ptr);

/**
 * Returns true if the underlying queue is full.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
struct ddog_ArrayQueue_BoolResult ddog_ArrayQueue_is_full(const struct ddog_ArrayQueue *queue_ptr);

/**
 * Returns the capacity of the ArrayQueue.
 * # Safety
 * The pointer is null or points to a valid memory location allocated by ArrayQueue_new.
 */
struct ddog_ArrayQueue_UsizeResult ddog_ArrayQueue_capacity(const struct ddog_ArrayQueue *queue_ptr);

DDOG_CHECK_RETURN struct ddog_Endpoint *ddog_endpoint_from_url(ddog_CharSlice url);

DDOG_CHECK_RETURN struct ddog_Endpoint *ddog_endpoint_from_filename(ddog_CharSlice filename);

DDOG_CHECK_RETURN struct ddog_Endpoint *ddog_endpoint_from_api_key(ddog_CharSlice api_key);

DDOG_CHECK_RETURN
struct ddog_Error *ddog_endpoint_from_api_key_and_site(ddog_CharSlice api_key,
                                                       ddog_CharSlice site,
                                                       struct ddog_Endpoint **endpoint);

void ddog_endpoint_set_timeout(struct ddog_Endpoint *endpoint, uint64_t millis);

void ddog_endpoint_set_test_token(struct ddog_Endpoint *endpoint, ddog_CharSlice token);

/**
 * Set whether to use the system DNS resolver when building the reqwest client.
 * If false, the default in-process resolver is used.
 */
void ddog_endpoint_set_use_system_resolver(struct ddog_Endpoint *endpoint,
                                           bool use_system_resolver);

void ddog_endpoint_drop(struct ddog_Endpoint*);

/**
 * Drops the error. It should not be used after this, though the
 * implementation tries to limit the damage in the case of use-after-free and
 * double-free scenarios.
 *
 * # Safety
 *
 * Only pass null or a pointer to a valid, mutable `ddog_Error`.
 */
void ddog_Error_drop(struct ddog_Error *error);

/**
 * Drops and frees a boxed error, such as the one returned by
 * `ddog_endpoint_from_api_key_and_site`. Null is accepted.
 */
void ddog_Error_free(struct ddog_Error *error);

/**
 * Returns a CharSlice of the error's message that is valid until the error
 * is dropped.
 * # Safety
 * Only pass null or a valid reference to a `ddog_Error`.
 */
ddog_CharSlice ddog_Error_message(const struct ddog_Error *error);

void ddog_MaybeError_drop(ddog_MaybeError);

/**
 * Creates a shared, updatable metadata handle initialized with default values.
 *
 * Use the metadata setters to configure or update its values.
 *
 * # Safety
 *
 * `out_handle` must point to valid, writable (uninitialized) memory for a
 * `ddog_MutableMetadataHandle *`.
 */
void ddog_mutable_metadata_new(struct ddog_MutableMetadataHandle **out_handle);

/**
 * Frees a `ddog_MutableMetadataHandle` handle.
 *
 * Call once this handle is no longer needed. It must not be used concurrently
 * with this call or accessed afterward. Other cloned handles remain valid.
 *
 * # Safety
 *
 * `handle` must be a valid mutable metadata handle obtained through [`ddog_mutable_metadata_new`]
 */
void ddog_mutable_metadata_free(struct ddog_MutableMetadataHandle *handle);

/**
 * Replaces the `runtime_id` held by the shared mutable metadata handle.
 *
 * # Safety
 *
 * `handle` must be a valid mutable metadata handle obtained through [`ddog_mutable_metadata_new`]
 */
DDOG_CHECK_RETURN
struct ddog_VoidResult ddog_mutable_metadata_set_runtime_id(const struct ddog_MutableMetadataHandle *handle,
                                                            ddog_CharSlice runtime_id);

/**
 * Replaces the `process_tags` held by the shared mutable metadata handle.
 *
 * # Safety
 *
 * `handle` must be a valid mutable metadata handle obtained through [`ddog_mutable_metadata_new`]
 */
DDOG_CHECK_RETURN
struct ddog_VoidResult ddog_mutable_metadata_set_process_tags(const struct ddog_MutableMetadataHandle *handle,
                                                              ddog_CharSlice process_tags);

/**
 * Atomically replaces runtime identity and instrumentation session ancestry.
 * Empty session strings omit the corresponding headers, overriding static configuration.
 * Strings are copied before returning; process tags are preserved.
 *
 * For a fork child, call after all native workers and sends have paused and before
 * `ddog_shared_runtime_after_fork_child`. This does not reset pending data or sequences.
 *
 * # Safety
 *
 * `handle` must be valid and all slices must remain valid for the duration of the call.
 */
DDOG_CHECK_RETURN
struct ddog_VoidResult ddog_mutable_metadata_set_identity(const struct ddog_MutableMetadataHandle *handle,
                                                          ddog_CharSlice runtime_id,
                                                          ddog_CharSlice session_id,
                                                          ddog_CharSlice root_session_id,
                                                          ddog_CharSlice parent_session_id);

struct ddog_Option_U32 ddog_Option_U32_some(uint32_t v);

struct ddog_Option_U32 ddog_Option_U32_none(void);

/**
 * Drops a `ddog_StringWrapper`. It should not be used after this, though the
 * implementation tries to limit the damage in the case of use-after-free and
 * double-free scenarios.
 *
 * # Safety
 *
 * Only pass null or a pointer to a valid, mutable `ddog_StringWrapper`.
 */
void ddog_StringWrapper_drop(struct ddog_StringWrapper *s);

/**
 * Returns a CharSlice of the message.
 *
 * # Safety
 *
 * Only pass null or a valid reference to a `ddog_StringWrapper`.
 * The string should not be mutated nor dropped while the CharSlice is alive.
 */
ddog_CharSlice ddog_StringWrapper_message(const struct ddog_StringWrapper *s);

DDOG_CHECK_RETURN struct ddog_Vec_Tag ddog_Vec_Tag_new(void);

void ddog_Vec_Tag_drop(struct ddog_Vec_Tag);

/**
 * Creates a new Tag from the provided `key` and `value` by doing a utf8
 * lossy conversion, and pushes into the `vec`. The strings `key` and `value`
 * are cloned to avoid FFI lifetime issues.
 *
 * # Safety
 * The `vec` must be a valid reference.
 * The CharSlices `key` and `value` must point to at least many bytes as their
 * `.len` properties claim.
 */
DDOG_CHECK_RETURN
struct ddog_Vec_Tag_PushResult ddog_Vec_Tag_push(struct ddog_Vec_Tag *vec,
                                                 ddog_CharSlice key,
                                                 ddog_CharSlice value);

/**
 * # Safety
 * The `string`'s .ptr must point to a valid object at least as large as its
 * .len property.
 */
DDOG_CHECK_RETURN struct ddog_Vec_Tag_ParseResult ddog_Vec_Tag_parse(ddog_CharSlice string);

#ifdef __cplusplus
}  // extern "C"
#endif  // __cplusplus

#endif  /* DDOG_COMMON_H */
